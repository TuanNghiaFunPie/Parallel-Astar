#include <iostream>
#include <fstream>
#include <vector>
#include <cmath>
#include <chrono>
#include <iomanip>
#include <string>
#include <cuda_runtime.h>
#include <numeric>

using namespace std;
using namespace std::chrono;

struct Node { int id; float f_score; };

__global__ void astarKernel(
    const int* __restrict__ row_ptr, const int* __restrict__ col_index,
    const float* __restrict__ edge_weight, const float* __restrict__ coords, int V,
    const int* __restrict__ queries, int numQ,
    float* resCost, int* resPath, int* resExp, int* resMaxQ, float* resTime,
    float* g_all, int* p_all, Node* heap_all, bool* closed_all)
{
    int qid = blockIdx.x;
    if(qid>=numQ) return;
    int start = queries[2*qid], goal = queries[2*qid+1];
    float* g = g_all + qid*V;
    int* p = p_all + qid*V;
    Node* heap = heap_all + qid*V;
    bool* closed = closed_all + qid*V;

    // 1. Khởi tạo song song giữa các threads trong Block
    for(int i=threadIdx.x; i<V; i+=blockDim.x){
        g[i]=INFINITY;
        p[i]=-1;
        closed[i]=false;
    }
    
    __shared__ int s_heapSize;
    __shared__ int s_curr_id;
    __shared__ float s_g_cur;
    __shared__ int s_expanded;
    __shared__ int s_maxQ;
    __shared__ int s_push_count;
    __shared__ Node s_to_push[64];

    if(threadIdx.x == 0){
        s_heapSize = 0;
        s_expanded = 0;
        s_maxQ = 0;
    }
    __syncthreads();

    auto push=[&](Node n){
        int i=s_heapSize++;
        while(i>0){
            int pp=(i-1)/2;
            if(heap[pp].f_score<=n.f_score) break;
            heap[i]=heap[pp];
            i=pp;
        }
        heap[i]=n;
    };

    auto pop=[&]()->Node{
        Node top=heap[0];
        Node last=heap[--s_heapSize];
        int i=0;
        while(1){
            int l=2*i+1, r=2*i+2, s=i;
            if(l<s_heapSize&&heap[l].f_score<heap[s].f_score) s=l;
            if(r<s_heapSize&&heap[r].f_score<heap[s].f_score) s=r;
            if(s==i) break;
            heap[i]=heap[s];
            i=s;
        }
        heap[i]=last;
        return top;
    };

    float gx=coords[2*goal], gy=coords[2*goal+1];
    auto heuristic=[&](int u)->float{
        float dx=coords[2*u]-gx, dy=coords[2*u+1]-gy;
        return sqrtf(dx*dx+dy*dy);
    };

    clock_t startClk;
    if(threadIdx.x == 0){
        startClk = clock();
        g[start]=0.0f;
        push({start, heuristic(start)});
    }
    __syncthreads();

    while(1){
        // Step 1: Thread 0 lấy phần tử tối ưu ra khỏi heap
        if(threadIdx.x == 0){
            if(s_heapSize > 0){
                s_maxQ = max(s_maxQ, s_heapSize);
                Node cur = pop();
                if(closed[cur.id]){
                    s_curr_id = -1; // Đã duyệt rồi, bỏ qua
                } else {
                    closed[cur.id] = true;
                    s_expanded++;
                    if(cur.id == goal){
                        s_curr_id = -2; // Đã tới đích
                    } else {
                        s_curr_id = cur.id;
                        s_g_cur = g[cur.id];
                    }
                }
            } else {
                s_curr_id = -3; // Không tìm thấy đường
            }
            s_push_count = 0;
        }
        __syncthreads();

        // Kiểm tra điều kiện dừng
        if(s_curr_id == -2){
            if(threadIdx.x == 0){
                int pl=0;
                for(int n=goal; p[n]!=-1; n=p[n]) pl++;
                resCost[qid]=g[goal];
                resPath[qid]=pl;
                resExp[qid]=s_expanded;
                resMaxQ[qid]=s_maxQ;
                resTime[qid]=(float)(clock()-startClk)/CLOCKS_PER_SEC*1000.0f;
            }
            return;
        }
        if(s_curr_id == -3){
            if(threadIdx.x == 0){
                resCost[qid]=INFINITY;
                resPath[qid]=0;
                resExp[qid]=s_expanded;
                resMaxQ[qid]=s_maxQ;
                resTime[qid]=(float)(clock()-startClk)/CLOCKS_PER_SEC*1000.0f;
            }
            return;
        }

        // Step 2: Các thread trong Block song song duyệt neighbor
        if(s_curr_id >= 0){
            int u = s_curr_id;
            int start_edge = row_ptr[u];
            int end_edge = row_ptr[u+1];
            int num_neighbors = end_edge - start_edge;

            for(int i=threadIdx.x; i<num_neighbors; i+=blockDim.x){
                int edge_idx = start_edge + i;
                int nbr = col_index[edge_idx];
                float w = edge_weight[edge_idx];
                float tent = s_g_cur + w;
                if(tent < g[nbr]){
                    g[nbr] = tent;
                    p[nbr] = u;
                    int slot = atomicAdd(&s_push_count, 1);
                    if(slot < 64){
                        s_to_push[slot] = {nbr, tent + heuristic(nbr)};
                    }
                }
            }
        }
        __syncthreads();

        // Step 3: Thread 0 đẩy các neighbor hợp lệ vào Heap
        if(threadIdx.x == 0 && s_curr_id >= 0){
            int n_push = min(s_push_count, 64);
            for(int i=0; i<n_push; i++){
                push(s_to_push[i]);
            }
        }
        __syncthreads();
    }
}

vector<int> readIntFile(const string& fn){ vector<int> v; ifstream f(fn); int x; while(f>>x) v.push_back(x); return v; }
vector<float> readFloatFile(const string& fn){ vector<float> v; ifstream f(fn); float x; while(f>>x) v.push_back(x); return v; }
vector<float> readCoords(const string& fn, int V){ vector<float> v(2*V); ifstream f(fn); for(int i=0;i<V;i++) f>>v[2*i]>>v[2*i+1]; return v; }

int main(){
    const int NUM_RUNS=10, SCAL_TRIALS=3;
    vector<int> batchSizes = {1,10,50,100,500,1000};
    string dataDir = "data";
    auto row_ptr = readIntFile(dataDir+"/row_ptr.txt");
    auto col_idx = readIntFile(dataDir+"/col_index.txt");
    auto weights = readFloatFile(dataDir+"/data.txt");
    int V = row_ptr.size()-1, E = col_idx.size();
    auto coords = readCoords(dataDir+"/coords.txt", V);
    auto qvec = readIntFile(dataDir+"/queries.txt");
    int numQ = qvec.size()/2;
    vector<int> queries(qvec.begin(), qvec.end());
    cout<<"Graph: "<<V<<" nodes, "<<E<<" edges"<<endl;
    cout<<"Queries: "<<numQ<<" | Runs: "<<NUM_RUNS<<"\n\n";

    int *d_row,*d_col,*d_q; float *d_data,*d_coords;
    cudaMalloc(&d_row,row_ptr.size()*sizeof(int)); cudaMemcpy(d_row,row_ptr.data(),row_ptr.size()*sizeof(int),cudaMemcpyHostToDevice);
    cudaMalloc(&d_col,col_idx.size()*sizeof(int)); cudaMemcpy(d_col,col_idx.data(),col_idx.size()*sizeof(int),cudaMemcpyHostToDevice);
    cudaMalloc(&d_data,weights.size()*sizeof(float)); cudaMemcpy(d_data,weights.data(),weights.size()*sizeof(float),cudaMemcpyHostToDevice);
    cudaMalloc(&d_coords,2*V*sizeof(float)); cudaMemcpy(d_coords,coords.data(),2*V*sizeof(float),cudaMemcpyHostToDevice);
    cudaMalloc(&d_q,queries.size()*sizeof(int)); cudaMemcpy(d_q,queries.data(),queries.size()*sizeof(int),cudaMemcpyHostToDevice);

    float *d_cost,*d_time; int *d_path,*d_exp,*d_maxq;
    cudaMalloc(&d_cost,numQ*sizeof(float)); cudaMalloc(&d_time,numQ*sizeof(float));
    cudaMalloc(&d_path,numQ*sizeof(int)); cudaMalloc(&d_exp,numQ*sizeof(int)); cudaMalloc(&d_maxq,numQ*sizeof(int));

    float *d_g; int *d_p; Node *d_heap; bool *d_cl;
    cudaMalloc(&d_g,numQ*V*sizeof(float)); cudaMalloc(&d_p,numQ*V*sizeof(int));
    cudaMalloc(&d_heap,numQ*V*sizeof(Node)); cudaMalloc(&d_cl,numQ*V*sizeof(bool));

    vector<float> h_cost(numQ), h_time(numQ);
    vector<int> h_path(numQ), h_exp(numQ), h_maxq(numQ);
    vector<double> sumCost(numQ,0),sumTime(numQ,0),sumPath(numQ,0),sumExp(numQ,0),sumMaxQ(numQ,0);
    vector<float> kernelTimes;

    cudaEvent_t startEv, stopEv; cudaEventCreate(&startEv); cudaEventCreate(&stopEv);

    cout<<"Chạy song song (128 threads/block) "<<NUM_RUNS<<" lần trung bình...\n";
    for(int run=0; run<NUM_RUNS; run++){
        cudaEventRecord(startEv);
        astarKernel<<<numQ,128>>>(d_row,d_col,d_data,d_coords,V,d_q,numQ,d_cost,d_path,d_exp,d_maxq,d_time,d_g,d_p,d_heap,d_cl);
        cudaEventRecord(stopEv);
        cudaEventSynchronize(stopEv);
        float ms; cudaEventElapsedTime(&ms, startEv, stopEv);
        kernelTimes.push_back(ms);
        cudaMemcpy(h_cost.data(),d_cost,numQ*sizeof(float),cudaMemcpyDeviceToHost);
        cudaMemcpy(h_time.data(),d_time,numQ*sizeof(float),cudaMemcpyDeviceToHost);
        cudaMemcpy(h_path.data(),d_path,numQ*sizeof(int),cudaMemcpyDeviceToHost);
        cudaMemcpy(h_exp.data(),d_exp,numQ*sizeof(int),cudaMemcpyDeviceToHost);
        cudaMemcpy(h_maxq.data(),d_maxq,numQ*sizeof(int),cudaMemcpyDeviceToHost);
        for(int i=0;i<numQ;i++){ sumCost[i]+=h_cost[i]; sumTime[i]+=h_time[i]; sumPath[i]+=h_path[i]; sumExp[i]+=h_exp[i]; sumMaxQ[i]+=h_maxq[i]; }
        cout<<"Lần "<<run+1<<"/"<<NUM_RUNS<<": "<<ms<<" ms"<<endl;
    }

    double avgKernel = accumulate(kernelTimes.begin(), kernelTimes.end(),0.0)/NUM_RUNS;
    cout<<"\n=== KẾT QUẢ TRUNG BÌNH (MULTI-THREADS/BLOCK) ==="<<endl;
    cout<<"Thời gian kernel trung bình: "<<avgKernel<<" ms"<<endl;
    cout<<"Throughput: "<<(numQ/(avgKernel/1000.0))<<" queries/s"<<endl;

    cout<<"\n10 query đầu tiên:\n";
    cout<<left<<setw(4)<<"Q"<<setw(10)<<"Cost"<<setw(10)<<"Path"<<setw(12)<<"Expanded"<<setw(10)<<"MaxQ"<<setw(12)<<"Time(ms)"<<endl;
    cout<<string(60,'-')<<endl;
    for(int i=0;i<10;i++){
        cout<<left<<setw(4)<<("Q"+to_string(i+1))<<setw(10)<<fixed<<setprecision(1)<<sumCost[i]/NUM_RUNS<<setw(10)<<sumPath[i]/NUM_RUNS<<setw(12)<<sumExp[i]/NUM_RUNS<<setw(10)<<sumMaxQ[i]/NUM_RUNS<<setw(12)<<sumTime[i]/NUM_RUNS<<endl;
    }

    cout<<"\n=== KHẢ NĂNG MỞ RỘNG ==="<<endl;
    for(int bs : batchSizes){
        if(bs>numQ) continue;
        double totalBs=0;
        for(int t=0;t<SCAL_TRIALS;t++){
            cudaEventRecord(startEv);
            astarKernel<<<bs,128>>>(d_row,d_col,d_data,d_coords,V,d_q,bs,d_cost,d_path,d_exp,d_maxq,d_time,d_g,d_p,d_heap,d_cl);
            cudaEventRecord(stopEv);
            cudaEventSynchronize(stopEv);
            float ms; cudaEventElapsedTime(&ms, startEv, stopEv);
            totalBs+=ms;
        }
        double avgBs = totalBs/SCAL_TRIALS;
        cout<<"  "<<setw(4)<<bs<<" queries: "<<avgBs<<" ms  (throughput: "<<(bs/(avgBs/1000.0))<<" q/s)"<<endl;
    }

    cudaFree(d_row); cudaFree(d_col); cudaFree(d_data); cudaFree(d_coords); cudaFree(d_q);
    cudaFree(d_cost); cudaFree(d_time); cudaFree(d_path); cudaFree(d_exp); cudaFree(d_maxq);
    cudaFree(d_g); cudaFree(d_p); cudaFree(d_heap); cudaFree(d_cl);
    cudaEventDestroy(startEv); cudaEventDestroy(stopEv);
    return 0;
}
