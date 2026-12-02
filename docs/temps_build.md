powershell -NoProfile -Command "Measure-Command { docker compose pull --ignore-buildable | Out-Default }"
TotalSeconds 146,9601179

powershell -NoProfile -Command "Measure-Command { docker compose build api | Out-Default }"
TotalSeconds 120,9819754

powershell -NoProfile -Command "Measure-Command { docker compose build front | Out-Default }"
TotalSeconds 37,7202629

powershell -NoProfile -Command "Measure-Command { docker compose up -d | Out-Default }"
TotalSeconds 7,3169687

powershell -NoProfile -Command "Measure-Command { docker compose exec -T ollama ollama pull qwen3:8b | Out-Default }"
TotalSeconds 118,4880937

powershell -NoProfile -Command "Measure-Command { docker compose exec -T ollama ollama pull qwen3-embedding:0.6b | Out-Default }"
TotalSeconds 15,9776903


λ docker compose exec -T ollama nvidia-smi
Tue Dec  1 15:18:36 2026
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 595.83.02              Driver Version: 596.71         CUDA Version: 13.2     |
+-----------------------------------------+------------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id          Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |           Memory-Usage | GPU-Util  Compute M. |
|                                         |                        |               MIG M. |
|=========================================+========================+======================|
|   0  Quadro RTX 4000                On  |   00000000:01:00.0  On |                  N/A |
| 30%   45C    P8             16W /  125W |    1121MiB /   8192MiB |      5%      Default |
|                                         |                        |                  N/A |
+-----------------------------------------+------------------------+----------------------+

+-----------------------------------------------------------------------------------------+
| Processes:                                                                              |
|  GPU   GI   CI              PID   Type   Process name                        GPU Memory |
|        ID   ID                                                               Usage      |
|=========================================================================================|
|  No running processes found                                                             |
+-----------------------------------------------------------------------------------------+

λ docker compose exec -T ollama ollama list
NAME                    ID              SIZE      MODIFIED
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    About a minute ago
qwen3:8b                500a1f067a9f    5.2 GB    About a minute ago



docker buildx history ls
BUILD ID                    NAME                                   STATUS      CREATED AT      DURATION
qvpprevsf611j7qvgd1q49wgo   docker/front                           Completed   5 minutes ago   36.8s      Open
9iwt7r3pa0ek2m71404v5ogna   docker/api                             Completed   7 minutes ago   2m  0s     Open
8iigona8r3g0j2jz5kd8ubm4h   web                                    Completed   7 weeks ago     1.2s       Open
09mctm0b2oa64ch6usptdb8t6   api (runner)                           Completed   7 weeks ago     0.9s       Open
8bbbsbgg5nyyv8q9gtx25uy9t   api (test)                             Completed   7 weeks ago     1.2s       Open
f9gvkf63hdu0a7rth9bsakzyv   api (runner)                           Completed   7 weeks ago     1.0s       Open
wglcvxlk3i7dmunv7lxzikwqw   api (test)                             Completed   7 weeks ago     1.6s       Open
3f24bw43h1z058kl25zkr92sv   web                                    Completed   7 weeks ago     5.7s       Open
kizh275cy6zbk4cbdebq6i3s4   api (runner)                           Completed   7 weeks ago     1.5s       Open
qo54691t2drcc2ag4pssl1if1   api (test)                             Completed   7 weeks ago     15.5s      Open
wbzy5fx7vw2obnutr8g5jtuo8   ..xpress-mysql/backend (development)   Completed   7 weeks ago     42.5s      Open
mnlajw17q2cfhkd1g5752bftm   ..press-mysql/frontend (development)   Completed   7 weeks ago     1m  5s     Open
ntt243ly1kphcbxbpc7agsyou   docker/Dockerfile.prod (builder)       Completed   7 weeks ago     9.4s       Open
f43ayjxwp7ya8jbh9huk7rjdy   docker/Dockerfile.prod                 Completed   7 weeks ago     5.9s       Open
3nz6onsg2ics8y5cvs92b202o   docker/Dockerfile.prod                 Error       7 weeks ago     6.0s       Open
6xc0j1zegwuphrzsnzp14ir2g   docker/Dockerfile.prod                 Error       7 weeks ago     0.9s       Open
qrl7jbey662gwt4l81khi8abj   docker/Dockerfile.prod                 Error       7 weeks ago     0.8s       Open
yj5pp9jkaq5zknfo7xf6ej5c1   docker                                 Completed   7 weeks ago     4.4s       Open
jclqd8aueiiy90y03ispa0mn5   docker                                 Error       7 weeks ago     1.2s       Open
y8ygtk8ioz8582x1tbcqtpwrw   docker                                 Completed   7 weeks ago     34.9s      Open
ildrwgdi682dba9vedb2qjbqp   docker                                 Completed   7 weeks ago     1.4s       Open
ult5zt97yv25wq6fsg54r0lq3   docker                                 Completed   7 weeks ago     4.6s       Open
x2fdt10t1oafxtef1rboaz547   pinger                                 Completed   7 weeks ago     0.4s       Open
ks53cbb1sg09r4l0frvxksb3d   pinger                                 Completed   7 weeks ago     0.4s       Open
nzs9hwmzex2ekyk3r1nzma1il   pinger                                 Completed   7 weeks ago     0.5s       Open
6m44zoxq76ptzq0xkvpycjrw3   docker                                 Completed   7 weeks ago     1.0s       Open
0843c8hahh9ayswh0lgdm79ik   docker                                 Completed   7 weeks ago     0.9s       Open
et83y3opk9gyvdhc2ula9hccj   ateliers-docker                        Completed   7 weeks ago     1.0s       Open
9htl0fm63z6fc4a9mzn55b8gj   ateliers-docker                        Completed   7 weeks ago     4.7s       Open
4y7bpauh1ls60s0814dakt0v0   docker                                 Completed   7 weeks ago     4.8s       Open
nzha2wbxdnw29kz8fkd86hh9u   docker                                 Error       7 weeks ago     0.1s       Open
jbq0eh404wyrvtpguxd21x4cy   flask-sample-app                       Error       7 weeks ago     0.6s       Open
kw5u36qq5kr7jl2eq8j8rj1h7   flask-sample-app                       Error       7 weeks ago     1.0s       Open
ihiqrkanz65hqrrxldm9qs3af   test_docker                            Completed   7 weeks ago     0.7s       Open


λ docker images
                                                                                                                       i Info →   U  In UseIMAGE                            ID             DISK USAGE   CONTENT SIZE   EXTRA
adminer:latest                   cb8e97bff72b        232MB         54.3MB    U
chromadb/chroma:1.5.9            1e0b73a187a2        826MB          176MB    U
ollama/ollama:0.40.19            7e8c7ba387b1       8.55GB         3.43GB    U
postgres:16                      ce8115080264        667MB          172MB    U
projet_nutriscope-api:latest     dd5ea60a3b66       2.32GB          650MB    U
projet_nutriscope-front:latest   1b571414103d        814MB          187MB    U

============================================ test session starts =============================================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0 -- c:\Users\Administrateur\Documents\Programmation\projet_nutriscope\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\Administrateur\Documents\Programmation\projet_nutriscope
configfile: pyproject.toml
plugins: anyio-4.16.0, langsmith-0.16.2, platformdirs-4.14.3
collected 1 item

tests/api/test_factice.py::test_health PASSED                                                           [100%]

============================================= 1 passed in 0.25s ==============================================