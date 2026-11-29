import sys, json, time, os
sys.stdout.reconfigure(encoding='utf-8')
base = os.path.dirname(os.path.abspath(__file__))
cmd = {
    "command": "echo hello-from-sandbox && dir C:\\Users\\WDAGUtilityAccount\\Desktop",
    "timestamp": time.time(),
}
with open(os.path.join(base, 'sandbox_cmd.json'), 'w', encoding='utf-8') as f:
    json.dump(cmd, f, ensure_ascii=False)
print('命令已写入，等待沙盒执行...')
res_path = os.path.join(base, 'sandbox_result.json')
for _ in range(25):
    time.sleep(1)
    if os.path.exists(res_path):
        try:
            data = json.loads(open(res_path, encoding='utf-8-sig').read())
        except Exception:
            continue
        if data.get('cmd_ts', 0) >= cmd['timestamp'] - 1:
            print('stdout:', (data.get('stdout') or '')[:300].replace(chr(10), ' | '))
            print('rc:', data.get('rc'))
            break
else:
    print('超时——监听器未响应')
