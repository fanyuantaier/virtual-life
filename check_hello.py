import sys, json, time, os
sys.stdout.reconfigure(encoding='utf-8')
base = os.path.dirname(os.path.abspath(__file__))
cmd_file = os.path.join(base, 'sandbox_cmd.json')
res_file = os.path.join(base, 'sandbox_result.json')

cmd = {
    "command": "type C:\\Users\\WDAGUtilityAccount\\Desktop\\hello.txt",
    "timestamp": time.time(),
}
with open(cmd_file, 'w', encoding='utf-8') as f:
    json.dump(cmd, f, ensure_ascii=False)

for _ in range(25):
    time.sleep(1)
    try:
        data = json.loads(open(res_file, encoding='utf-8-sig').read())
    except Exception:
        continue
    if data.get('cmd_ts', 0) >= cmd['timestamp'] - 1:
        out = data.get('stdout', '')
        print('rc:', data.get('rc'))
        print('hello.txt 内容:', repr(out[:300]))
        break
else:
    print('timeout')
