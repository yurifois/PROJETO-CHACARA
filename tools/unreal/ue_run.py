"""Roda um script Python dentro do Unreal Editor aberto, pela API do Remote Control (só localhost).

Uso: python tools/unreal/ue_run.py tools/unreal/<script>.py [args...]
O script roda no editor com sys.argv = [script, args...]; o que ele imprimir é gravado em
<script>.out.txt ao lado dele (o Remote Control não devolve a saída) e mostrado aqui.
Requer no projeto: Remote Control com execução remota de Python e
PythonScriptLibrary.ExecutePythonCommand na lista de funções permitidas.
"""
import json, os, sys, time, urllib.request

script = os.path.abspath(sys.argv[1]).replace("\\", "/")
out = script[:-3] + ".out.txt"
if os.path.exists(out):
    os.remove(out)
code = (
    "import sys, io, traceback\n"
    f"sys.argv = {json.dumps([script] + sys.argv[2:])}\n"
    "_buf = io.StringIO(); _old = sys.stdout; sys.stdout = _buf\n"
    "try:\n"
    f"    exec(compile(open({script!r}, encoding='utf-8').read(), {script!r}, 'exec'), {{'__name__': '__main__'}})\n"
    "except Exception:\n"
    "    traceback.print_exc(file=_buf)\n"
    "finally:\n"
    "    sys.stdout = _old\n"
    f"    open({out!r}, 'w', encoding='utf-8').write(_buf.getvalue())\n"
)
body = json.dumps({"objectPath": "/Script/PythonScriptPlugin.Default__PythonScriptLibrary",
                   "functionName": "ExecutePythonCommand", "parameters": {"PythonCommand": code}}).encode()
req = urllib.request.Request("http://127.0.0.1:30010/remote/object/call", body, method="PUT",
                             headers={"Content-Type": "application/json"})
t = time.time()
resp = urllib.request.urlopen(req, timeout=3600).read().decode()
print(f"[{time.time() - t:.1f}s] {resp.strip()}")
if os.path.exists(out):
    print(open(out, encoding="utf-8").read())
