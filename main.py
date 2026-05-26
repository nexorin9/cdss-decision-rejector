"""
CDSS决策拒绝权演示器 - FastAPI主应用
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from src.api import router

# 创建FastAPI应用
app = FastAPI(
    title="CDSS决策拒绝权演示器",
    description="展示CIS临床决策支持系统中AI辅助结论的「可拒绝权」与「可追溯性」设计",
    version="1.0.0"
)

# 配置CORS：允许本地开发前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(router)

# 挂载静态文件目录
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# 健康检查端点
@app.get("/")
async def root():
    return {"message": "CDSS Decision Rejector API", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)