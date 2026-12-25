import torch,time
torch.set_num_threads(4)
for dt in (torch.float32,torch.bfloat16):
    a=torch.randn(4096,3072,dtype=dt); b=torch.nn.Linear(3072,9216,bias=False,dtype=dt)
    with torch.inference_mode():
        b(a); t=time.time(); [b(a) for _ in range(4)]; e=time.time()-t; print(dt, round(4*2*4096*3072*9216/e/1e9),'GFLOPS')
