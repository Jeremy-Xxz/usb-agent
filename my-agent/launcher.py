"""USB 版啟動器：顯示版本 → 啟動本地模型 → 檢查網路 → 執行 Agent → 結束時關閉模型"""
import os
import sys
import time
import ctypes
import subprocess
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # 嵌入式 Python 不一定會自動加入腳本資料夾
USB = os.path.dirname(HERE)

PORT = 8080
LLAMA = os.path.join(USB, "runtime", "llama", "llama-server.exe")
MODEL = os.path.join(USB, "models", "model.gguf")
WORKSPACE = os.path.join(USB, "workspace")
CTX = os.environ.get("AGENT_CTX", "16384")  # 模型一次能看的長度，越大越吃記憶體（要和 local_agent.py 一致）
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# local_agent 在匯入時就會讀這些環境變數，所以要先設定
os.environ["LOCAL_BASE_URL"] = f"http://127.0.0.1:{PORT}/v1"
os.environ.setdefault("LOCAL_MODEL", "model")

try:
    import local_agent
    import providers
    import runner
    import web_tools
except ImportError as e:
    print(f"缺少必要套件或檔案：{e}")
    print(r"請確認已執行：E:\runtime\python\python.exe -m pip install openai")
    input("按 Enter 結束...")
    sys.exit(1)


# ---------- Windows：視窗被直接關掉時，也要把模型伺服器一起結束 ----------
# 做法：建立一個 Job Object（設定「控制代碼關閉時終止裡面的程式」），把 llama-server 放進去。
# 這個程序結束時（正常離開、按 X 關視窗、被強制結束），作業系統都會自動終止它。
class _IoCounters(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class _BasicLimits(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", ctypes.c_uint32), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", ctypes.c_uint32),
                ("SchedulingClass", ctypes.c_uint32)]


class _ExtLimits(ctypes.Structure):
    _fields_ = [("Basic", _BasicLimits), ("Io", _IoCounters), ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]


_JOB = None   # 必須一直保留，不能被回收；程序結束時作業系統才會關閉它
_K32 = None


def _kernel32():
    global _K32
    if _K32 is None:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        k.CreateJobObjectW.restype = ctypes.c_void_p
        k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
        k.SetInformationJobObject.restype = ctypes.c_int
        k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        k.AssignProcessToJobObject.restype = ctypes.c_int
        k.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        k.OpenProcess.restype = ctypes.c_void_p
        k.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_wchar_p,
                                                 ctypes.POINTER(ctypes.c_uint32)]
        k.QueryFullProcessImageNameW.restype = ctypes.c_int
        k.CloseHandle.argtypes = [ctypes.c_void_p]
        _K32 = k
    return _K32


def _make_job():
    job = _kernel32().CreateJobObjectW(None, None)
    if not job:
        return None
    info = _ExtLimits()
    info.Basic.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not _kernel32().SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
        return None
    return job


def guard_process(proc):
    """把模型伺服器放進 Job Object；成功回傳 True。非 Windows 或失敗回傳 False。"""
    global _JOB
    if os.name != "nt":
        return False
    try:
        if _JOB is None:
            _JOB = _make_job()
        if not _JOB:
            return False
        return bool(_kernel32().AssignProcessToJobObject(_JOB, int(proc._handle)))
    except Exception:
        return False


# ---------- 清掉上次沒關乾淨、留在背景的模型伺服器 ----------
def parse_listener_pid(netstat_text, port):
    """從 `netstat -ano` 的輸出找出正在監聽指定埠的程式 PID（不依賴系統語言）。"""
    for line in netstat_text.splitlines():
        parts = line.split()
        if (len(parts) >= 5 and parts[0].upper() == "TCP" and parts[1].endswith(f":{port}")
                and parts[2].endswith(":0")):
            try:
                return int(parts[4])
            except ValueError:
                continue
    return None


def process_path(pid):
    try:
        k = _kernel32()
        h = k.OpenProcess(0x1000, 0, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(32768)
            size = ctypes.c_uint32(len(buf))
            if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                return buf.value
        finally:
            k.CloseHandle(h)
    except Exception:
        pass
    return ""


def is_ours(exe_path):
    """這個程式是不是放在這支 USB 的 runtime\\llama 底下。"""
    if not exe_path:
        return False
    base = os.path.normcase(os.path.join(USB, "runtime", "llama")) + os.sep
    return os.path.normcase(os.path.abspath(exe_path)).startswith(base)


def port_owner():
    """回傳占用模型埠的 (PID, 程式路徑)；沒有或無法判斷時回傳 (None, "")。只在 Windows 檢查。"""
    if os.name != "nt":
        return None, ""
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                             timeout=15, creationflags=NO_WINDOW).stdout
    except Exception:
        return None, ""
    pid = parse_listener_pid(out, PORT)
    return (pid, process_path(pid)) if pid else (None, "")


def clear_stale_server():
    """上次沒關乾淨的話，這支 USB 的 llama-server 可能還占著埠、鎖著模型檔，先把它關掉。"""
    pid, exe = port_owner()
    if not (pid and is_ours(exe)):
        return
    print(f"偵測到上次沒有關閉的模型伺服器（PID {pid}），正在關閉並重新啟動……")
    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, timeout=15, creationflags=NO_WINDOW)
    for _ in range(20):  # 最多等 10 秒，等埠釋放
        time.sleep(0.5)
        if port_owner()[0] != pid:
            return


def print_header():
    line = "=" * 46
    print(line)
    print(f"  USB 隨身 Agent  v{local_agent.VERSION}")
    print(line)


def healthy():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def start_server():
    cmd = [LLAMA, "-m", MODEL, "--port", str(PORT), "--jinja", "-c", CTX]
    cmd += os.environ.get("AGENT_SERVER_ARGS", "").split()  # 額外參數，例如 --reasoning-budget 0
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)


def stop_server(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def report_network():
    online = web_tools.check_online()
    os.environ["AGENT_ONLINE"] = "1" if online else "0"  # 讓 Agent 畫面沿用，不用再檢查一次
    if online:
        print("網路連線：已連線")
    else:
        print("網路連線：未連線（離線模式：只能使用本地功能，查資料與雲端無法使用）")
    print(providers.describe_cloud(providers.cloud_provider()))
    print(runner.describe_status(runner.find_compiler(providers.USB)))


def main():
    preset = sys.argv[1] if len(sys.argv) > 1 else None
    print_header()
    for path, name in ((LLAMA, "llama-server.exe"), (MODEL, "model.gguf")):
        if not os.path.isfile(path):
            print(f"找不到 {name}：{path}")
            return

    proc = None
    try:
        clear_stale_server()
        if healthy():
            print("偵測到模型伺服器已在執行（不是這支 USB 啟動的），直接使用，結束時不會關閉它。")
            report_network()
        else:
            print("正在啟動本地模型……（從 USB 第一次載入可能需要 1～2 分鐘）")
            proc = start_server()
            if os.name == "nt" and not guard_process(proc):
                print("[警告] 無法設定「關閉視窗時自動結束模型」，請務必用 /quit 離開，否則模型會留在背景、USB 無法退出。")
            report_network()  # 利用模型載入的時間檢查網路
            t0 = time.time()
            while not healthy():
                if proc.poll() is not None:
                    print(f"\n模型伺服器異常結束（代碼 {proc.returncode}）。可能是記憶體不足、檔案損毀，或 {PORT} 埠被其他程式占用。")
                    return
                if time.time() - t0 > 600:
                    print("\n等待超過 10 分鐘，已放棄。")
                    return
                print(f"\r  載入中… 已等待 {int(time.time() - t0)} 秒", end="", flush=True)
                time.sleep(2)
            print(f"\r模型已就緒（耗時 {int(time.time() - t0)} 秒）。          ")

        local_agent.run(WORKSPACE, preset)
    finally:
        stop_server(proc)


if __name__ == "__main__":
    main()
