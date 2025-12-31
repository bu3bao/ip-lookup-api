"""
IP Location Lookup API
使用 DrissionPage 绕过 Cloudflare 验证，获取高精度 IP 归属地信息
"""

import re
import os
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, JSONResponse
from DrissionPage import ChromiumPage, ChromiumOptions
from contextlib import asynccontextmanager
import threading
import time

# 全局浏览器实例（复用以提高性能）
browser_lock = threading.Lock()
browser_instance = None

def get_browser():
    """获取或创建浏览器实例"""
    global browser_instance
    if browser_instance is None:
        co = ChromiumOptions()
        co.headless(True)
        co.set_user_agent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')
        
        # Docker 环境下使用 Chromium 路径
        chrome_path = os.environ.get('CHROME_PATH')
        if chrome_path:
            co.set_browser_path(chrome_path)
        
        # Docker 环境下需要额外参数
        co.set_argument('--no-sandbox')
        co.set_argument('--disable-dev-shm-usage')
        co.set_argument('--disable-gpu')
        co.set_argument('--disable-software-rasterizer')
        co.set_argument('--disable-extensions')
        
        browser_instance = ChromiumPage(co)
    return browser_instance

def close_browser():
    """关闭浏览器实例"""
    global browser_instance
    if browser_instance:
        try:
            browser_instance.quit()
        except:
            pass
        browser_instance = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    yield
    # 应用关闭时清理浏览器
    close_browser()

app = FastAPI(
    title="IP Location Lookup API",
    description="高精度 IP 归属地查询服务，使用 DrissionPage 绕过 Cloudflare 验证",
    version="1.0.0",
    lifespan=lifespan
)

# 允许跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def lookup_ip(ip: str, source: str = "ping0") -> dict:
    """
    查询 IP 位置信息
    
    Args:
        ip: 要查询的 IP 地址
        source: 数据源 (ping0 或 iplark)
    
    Returns:
        包含位置信息的字典
    """
    if source == "ping0":
        url = f"https://ping0.cc/ip/{ip}"
        pattern = r"window\.loc\s*=\s*[`'\"](.*?)[`'\"]"
    elif source == "iplark":
        url = f"https://iplark.com/{ip}"
        pattern = r"window\.loc\s*=\s*[`'\"](.*?)[`'\"]"
    else:
        raise ValueError(f"Unknown source: {source}")
    
    with browser_lock:
        page = get_browser()
        
        try:
            page.get(url)
            # 等待页面加载和验证通过
            time.sleep(2)
            
            html = page.html
            match = re.search(pattern, html)
            
            if match:
                location = match.group(1)
                return {
                    "success": True,
                    "ip": ip,
                    "location": location,
                    "source": source
                }
            else:
                # 检查是否仍在验证中
                if "turnstile" in html.lower() or "captcha" in html.lower():
                    # 多等一会儿再试
                    time.sleep(3)
                    html = page.html
                    match = re.search(pattern, html)
                    if match:
                        return {
                            "success": True,
                            "ip": ip,
                            "location": match.group(1),
                            "source": source
                        }
                
                return {
                    "success": False,
                    "ip": ip,
                    "error": "Location not found or blocked",
                    "source": source
                }
        except Exception as e:
            return {
                "success": False,
                "ip": ip,
                "error": str(e),
                "source": source
            }

@app.get("/", response_class=PlainTextResponse)
async def root():
    """健康检查"""
    return "IP Location Lookup API is running"

@app.get("/health")
async def health():
    """健康检查 JSON"""
    return {"status": "ok", "service": "ip-lookup-api"}

@app.get("/lookup/{ip}")
async def lookup(
    ip: str,
    source: str = Query(default="ping0", description="数据源: ping0 或 iplark"),
    format: str = Query(default="json", description="返回格式: json 或 text")
):
    """
    查询 IP 地址归属地
    
    - **ip**: 要查询的 IP 地址
    - **source**: 数据源 (ping0 或 iplark)
    - **format**: 返回格式 (json 或 text)
    """
    # 简单的 IP 格式验证
    ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if not re.match(ip_pattern, ip):
        raise HTTPException(status_code=400, detail="Invalid IP address format")
    
    result = lookup_ip(ip, source)
    
    if format == "text":
        if result["success"]:
            return PlainTextResponse(result["location"])
        else:
            raise HTTPException(status_code=404, detail=result.get("error", "Unknown error"))
    
    return result

@app.get("/lookup")
async def lookup_query(
    ip: str = Query(..., description="要查询的 IP 地址"),
    source: str = Query(default="ping0", description="数据源: ping0 或 iplark"),
    format: str = Query(default="json", description="返回格式: json 或 text")
):
    """
    通过查询参数查询 IP 地址归属地
    
    - **ip**: 要查询的 IP 地址
    - **source**: 数据源 (ping0 或 iplark)
    - **format**: 返回格式 (json 或 text)
    """
    return await lookup(ip, source, format)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
