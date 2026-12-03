# -*- coding: utf-8 -*-
"""一键获取 SWU fighter-auth-token。

原理：启动一个独立 Chrome（不影响你现有浏览器）→ 打开 of.swu.edu.cn →
你用钉钉扫码登录 → 脚本自动从 localStorage / sessionStorage 里读出 token。

用法：
    python get_token_from_browser.py            # 默认等待 300 秒
    python get_token_from_browser.py --timeout 600
    python get_token_from_browser.py --no-checkin   # 只取 token
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

try:
    from websocket import create_connection
except ImportError:  # pragma: no cover
    print("缺少依赖 websocket-client，请先运行：pip install -r requirements.txt")
    raise SystemExit(1)

URL = 'https://of.swu.edu.cn/'
# 新版门户把 token 存在 access_token；旧版/其它部署可能是 fighter-auth-token / token
TOKEN_KEYS = ['access_token', 'fighter-auth-token', 'token', 'userToken', 'USER_TOKEN']

CANDIDATES = [
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
]

PORT = 9333
# 本地调试端口必须直连，不能被系统代理接管
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _reconfigure_stdio():
    if sys.platform == 'win32':
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass


def find_browser():
    for p in CANDIDATES:
        if os.path.exists(p):
            return p
    for name in ('chrome', 'chrome.exe', 'msedge', 'msedge.exe'):
        p = shutil.which(name)
        if p:
            return p
    return None


def start_browser(exe, port, profile, no_sandbox=False):
    args = [
        exe,
        '--remote-debugging-port=%d' % port,
        '--user-data-dir=' + profile,
        '--no-first-run',
        '--no-default-browser-check',
        '--disable-popup-blocking',
        '--disable-background-timer-throttling',
        '--disable-renderer-backgrounding',
        URL,
    ]
    if no_sandbox:
        # 部分受限环境（企业策略/沙箱/远程桌面）里 Chrome 沙箱会直接退出，
        # 兼容模式只在常规启动失败时自动启用。
        args.insert(1, '--no-sandbox')
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def cleanup(proc, profile):
    try:
        proc.terminate()
    except Exception:
        pass
    time.sleep(0.5)
    shutil.rmtree(profile, ignore_errors=True)


def get_json(path, retries=40):
    for _ in range(retries):
        try:
            with _OPENER.open('http://127.0.0.1:%d%s' % (PORT, path), timeout=2) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception:
            time.sleep(0.5)
    return None


def eval_js(ws, expr):
    mid = 1
    ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                        'params': {'expression': expr, 'returnByValue': True}}))
    deadline = time.time() + 5
    while time.time() < deadline:
        try:
            resp = json.loads(ws.recv())
        except Exception:
            return None
        if resp.get('id') == mid:
            return (resp.get('result') or {}).get('result', {}).get('value')
    return None


# 同时查 localStorage / sessionStorage：
# 勾选「记住我」→ localStorage；没勾选 → sessionStorage（原脚本只查 localStorage，会漏）
PARSE_JS = """
(function () {
  var keys = %s;
  var stores = [];
  try { stores.push(window.localStorage); } catch (e) {}
  try { stores.push(window.sessionStorage); } catch (e) {}
  var i, s, raw, v, t;
  for (s = 0; s < stores.length; s++) {
    for (i = 0; i < keys.length; i++) {
      raw = stores[s].getItem(keys[i]);
      if (!raw) continue;
      try {
        v = JSON.parse(raw);
        if (typeof v === 'string' && v) return v;
        if (v && typeof v === 'object') {
          t = v.token || v.value || v.access_token || v.fighterAuthToken || null;
          if (t) return String(t);
        }
      } catch (e) {}
      if (raw.length < 200) return raw;
    }
  }
  // 兜底：扫描所有 key 名里带 token 的项（学校改 key 名时还能取到）
  for (s = 0; s < stores.length; s++) {
    for (i = 0; i < stores[s].length; i++) {
      var k = stores[s].key(i);
      if (!k || k.toLowerCase().indexOf('token') === -1) continue;
      raw = stores[s].getItem(k);
      if (raw && raw.length < 200) return raw;
    }
  }
  return null;
})()
""" % json.dumps(TOKEN_KEYS)


def manual_help():
    print('')
    print('=' * 62)
    print('  手动获取 token（任选一种）：')
    print('')
    print('  方法 A：F12 → Application（应用）')
    print('    1. 在已登录的 of.swu.edu.cn 页面按 F12')
    print('    2. 左侧 Application → Storage → Local Storage → https://of.swu.edu.cn')
    print("    3. 找 key「access_token」，复制它的值")
    print('    4. 如果没有，再看 Session Storage（未勾选「记住我」时 token 存这里）')
    print('')
    print('  方法 B：F12 → Console（控制台），粘贴这一行回车：')
    print("    copy(localStorage.getItem('access_token')||sessionStorage.getItem('access_token'))")
    print('    剪贴板里就是 token，粘贴到 .token_cache 或设置 SWU_TOKEN')
    print('')
    print('  方法 C：F12 → Network（网络）')
    print('    随便点开一个 /fighter-... 请求 → Request Headers')
    print('    复制 fighter-auth-token 请求头的值')
    print('=' * 62)
    print('')


def main():
    _reconfigure_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument('--timeout', type=int, default=300)
    ap.add_argument('--port', type=int, default=9333)
    ap.add_argument('--no-checkin', action='store_true', help='只取 token，不自动打卡')
    args = ap.parse_args()

    global PORT
    PORT = args.port

    exe = find_browser()
    if not exe:
        print('❌ 找不到 Chrome / Edge，请先安装 Chrome，或按下面的方法手动获取。')
        manual_help()
        return 1

    profile = tempfile.mkdtemp(prefix='swu-token-profile-')
    print('启动浏览器：', exe)
    proc = start_browser(exe, PORT, profile)

    ver = get_json('/json/version', retries=12)
    if not ver:
        print('  ⚠️ 常规启动没有连上调试端口，改用兼容模式（--no-sandbox）重试…')
        cleanup(proc, profile)
        profile = tempfile.mkdtemp(prefix='swu-token-profile-')
        proc = start_browser(exe, PORT, profile, no_sandbox=True)
        ver = get_json('/json/version', retries=20)
    if not ver:
        print('❌ 无法连接 Chrome 调试端口，可能端口被占用（可换 --port）')
        cleanup(proc, profile)
        return 1

    print('')
    print('=' * 62)
    print('  请在刚打开的浏览器窗口里操作：')
    print('    1. 点右上角「登录」')
    print('    2. 用钉钉扫码完成登录')
    print('    3. 等脚本自动读取 token（最多 %d 秒）' % args.timeout)
    print('=' * 62)
    print('')

    deadline = time.time() + args.timeout
    token = None
    ws = None
    ws_target_id = None
    last_note = 0
    connected_note = False

    while time.time() < deadline:
        targets = get_json('/json', retries=3)
        pages = [t for t in (targets or []) if t.get('type') == 'page']
        portal = [t for t in pages if 'of.swu.edu.cn' in (t.get('url') or '')]
        target = portal[0] if portal else None
        if target:
            try:
                if ws is None or ws_target_id != target.get('id'):
                    try:
                        if ws:
                            ws.close()
                    except Exception:
                        pass
                    ws = None
                    try:
                        ws = create_connection(
                            target['webSocketDebuggerUrl'], timeout=5,
                            http_no_proxy=['127.0.0.1', 'localhost', '::1'],
                        )
                    except TypeError:
                        ws = create_connection(target['webSocketDebuggerUrl'], timeout=5)
                    ws_target_id = target.get('id')
                    connected_note = False
                if not connected_note:
                    here = eval_js(ws, 'location.href')
                    if here and here != 'about:blank':
                        print('  ✅ 已接管页面: %s' % str(here)[:90])
                        connected_note = True
                val = eval_js(ws, PARSE_JS)
                if val:
                    token = str(val).strip()
                    break
            except Exception:
                try:
                    if ws:
                        ws.close()
                except Exception:
                    pass
                ws = None
        now = time.time()
        if now - last_note > 10:
            print('  …等待扫码登录中（剩余 %.0f 秒）' % (deadline - now))
            last_note = now
        time.sleep(1.5)

    if ws:
        try:
            ws.close()
        except Exception:
            pass

    if not token:
        print('\n❌ 超时，没读到 token')
        print('   请确认已用钉钉扫码并成功进入 of.swu.edu.cn 首页')
        manual_help()
        cleanup(proc, profile)
        return 1

    print('\n✅ 读取成功！token 长度:', len(token))
    print('   token:', token)

    # 先验证 token 是否真的有效（不依赖打卡时段）
    student_id = None
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from get_info import ApiError, TokenExpired, get_student_id
        try:
            student_id = get_student_id(token)
            print('   ✅ token 有效，学号:', student_id)
        except TokenExpired:
            print('   ⚠️ 这个 token 已被学校判为失效，请重新扫码')
        except ApiError as exc:
            print('   ⚠️ 验证 token 时接口异常：%s' % exc)
    except Exception as exc:
        print('   ⚠️ 无法验证 token：%s: %s' % (type(exc).__name__, exc))

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.token_cache')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(token)
    print('\n   已保存到:', out)

    if not args.no_checkin and student_id:
        print('\n' + '=' * 62)
        print('  直接用这个 token 执行打卡…')
        print('=' * 62)
        try:
            from check_in import MESSAGES, check_in as do_check_in
            result = do_check_in(token=token)
            print('  返回码: %s' % result)
            print('  %s' % MESSAGES.get(result, '未知结果'))
        except Exception as exc:
            print('  ❌ 打卡出错: %s: %s' % (type(exc).__name__, exc))

    print('\n   手动用法：')
    print('     $env:SWU_TOKEN = "%s"' % token)
    print('     python check_in.py')
    cleanup(proc, profile)
    print('\n   （临时浏览器已关闭）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
