"""
启动脚本：同时启动后端和前端服务。
"""
import subprocess
import sys
import signal
import os
import threading
import time


def print_output(process, name):
    """实时打印子进程输出."""
    for line in iter(process.stdout.readline, ''):
        if line:
            print(f"[{name}] {line.rstrip()}")


def run_services():
    """启动后端和前端服务."""
    print("=" * 50)
    print("SearchLLM-Exp 启动中...")
    print("=" * 50)
    
    # 获取当前 Python 解释器路径
    python_executable = sys.executable
    
    # 启动后端服务
    print("\n正在启动后端服务 (FastAPI)...")
    backend_process = subprocess.Popen(
        [python_executable, "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        cwd=os.path.dirname(os.path.abspath(__file__))
    )
    
    # 等待后端启动
    time.sleep(2)
    
    # 启动前端服务
    print("正在启动前端服务 (Streamlit)...")
    frontend_process = subprocess.Popen(
        [python_executable, "-m", "streamlit", "run", "frontend/app.py", "--server.port", "8501"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        cwd=os.path.dirname(os.path.abspath(__file__))
    )
    
    # 启动输出打印线程
    backend_thread = threading.Thread(target=print_output, args=(backend_process, "Backend"), daemon=True)
    frontend_thread = threading.Thread(target=print_output, args=(frontend_process, "Frontend"), daemon=True)
    backend_thread.start()
    frontend_thread.start()
    
    print("\n" + "=" * 50)
    print("服务启动完成！")
    print("后端 API: http://localhost:8000")
    print("前端界面: http://localhost:8501")
    print("按 Ctrl+C 停止所有服务")
    print("=" * 50 + "\n")
    
    def signal_handler(sig, frame):
        """处理 Ctrl+C 信号."""
        print("\n正在停止服务...")
        backend_process.terminate()
        frontend_process.terminate()
        
        try:
            backend_process.wait(timeout=5)
            frontend_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            backend_process.kill()
            frontend_process.kill()
        
        print("服务已停止")
        sys.exit(0)
    
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    
    # Windows 平台需要特殊处理
    if sys.platform == "win32":
        # Windows 下使用不同的方式处理
        try:
            while True:
                # 检查进程是否还在运行
                if backend_process.poll() is not None:
                    print("后端服务已停止")
                    break
                if frontend_process.poll() is not None:
                    print("前端服务已停止")
                    break
                time.sleep(1)
        except KeyboardInterrupt:
            signal_handler(None, None)
    else:
        # Unix/Linux 平台
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            signal_handler(None, None)


if __name__ == "__main__":
    run_services()
