from fastapi import FastAPI, HTTPException
from kubernetes import client, config
from pydantic import BaseModel

# 加载 K8S 配置
try:
    config.load_kube_config()  # 适用于本地 K8S
except Exception:
    config.load_incluster_config()  # 适用于 K8S Pod 内部

app = FastAPI()
k8s_api = client.CoreV1Api()

# 定义 Service 创建/更新模型
class ServiceModel(BaseModel):
    name: str
    namespace: str
    port: int
    target_port: int
    selector: dict

# 获取所有 Namespace
@app.get("/namespaces")
def list_namespaces():
    namespaces = k8s_api.list_namespace()
    return [ns.metadata.name for ns in namespaces.items]

# 获取所有 Service
@app.get("/services/{namespace}")
def list_services(namespace: str):
    services = k8s_api.list_namespaced_service(namespace)
    return [{"name": svc.metadata.name} for svc in services.items]

# 删除指定 Service
@app.delete("/service/{namespace}/{service_name}")
def delete_service(namespace: str, service_name: str):
    try:
        k8s_api.delete_namespaced_service(service_name, namespace)
        return {"message": f"Service {service_name} deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# 创建 Service
@app.post("/service")
def create_service(service: ServiceModel):
    body = client.V1Service(
        metadata=client.V1ObjectMeta(name=service.name),
        spec=client.V1ServiceSpec(
            selector=service.selector,
            ports=[client.V1ServicePort(port=service.port, target_port=service.target_port)]
        )
    )
    k8s_api.create_namespaced_service(namespace=service.namespace, body=body)
    return {"message": "Service created successfully"}

# 启动服务
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

