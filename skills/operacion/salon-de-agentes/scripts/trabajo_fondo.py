#!/usr/bin/env python
"""trabajo_fondo.py — cuenta el trabajo en segundo plano de cada chat leyendo el ENTORNO de los procesos vivos.

Por qué: un agente puede responder y dejar trabajo corriendo DESPEGADO de su runtime (wscript/nohup, un cron
sin agente, un Claude Code o Codex headless). Ese trabajo no aparece en el registro de procesos del agente ni
en sus delegaciones, y el chat se pinta «Realizado» con un render a medio hacer. Pero todo proceso hijo hereda
el entorno de quien lo lanzó: si tu runtime exporta el id del chat en una variable (Hermes: HERMES_SESSION_CHAT_ID),
basta con escanear los procesos y agrupar por esa variable.

Reglas:
- Se ignoran servidores e infraestructura de larga vida (lista INFRA, ampliable).
- Se cuentan TAREAS, no procesos: todo lo lanzado desde el mismo mensaje (variable de mensaje, opcional) es una
  tarea. En Windows las cadenas bash→env→python pierden el padre, así que la ascendencia no sirve para agrupar.
- Un agente headless (claude, codex, opencode…) cuenta como SUBAGENTE (= aprendiz), uno por agente raíz.

Requiere psutil (opcional: sin psutil devuelve {}). Licencia MIT.
Uso: python trabajo_fondo.py [--var HERMES_SESSION_CHAT_ID] [--var-mensaje HERMES_SESSION_MESSAGE_ID]
"""
import argparse, json, os

INFRA = ('browser_harness', 'conhost.exe', '_HERMES_RUNTIME_PASSTHROUGH', 'ComfyUI', 'main.py --listen',
         'http.server', 'ollama')
AGENTES = ('claude.exe', 'claude-code', 'codex', 'opencode')


def contar_por_entorno(var='HERMES_SESSION_CHAT_ID', var_mensaje='HERMES_SESSION_MESSAGE_ID',
                       infra=INFRA, agentes=AGENTES):
    """{chat: {'procesos_fondo': n, 'subagentes': n}} de los procesos vivos que llevan `var` en su entorno."""
    try:
        import psutil
    except ImportError:
        return {}
    yo = os.getpid()
    inc = {}
    for pr in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if pr.pid == yo:
                continue
            env = pr.environ() or {}
            chat = env.get(var)
            if not chat:
                continue
            cl = (pr.info['name'] or '') + ' ' + ' '.join(pr.info['cmdline'] or [])
            if any(k in cl for k in infra):
                continue
            tipo = 'subagentes' if any(k in cl.lower() for k in agentes) else 'procesos_fondo'
            inc[pr.pid] = (chat, tipo, env.get(var_mensaje) or f'pid{pr.pid}', pr)
        except Exception:
            continue
    out, tareas = {}, set()
    for pid, (chat, tipo, msg, pr) in inc.items():
        cuenta = out.setdefault(chat, {'procesos_fondo': 0, 'subagentes': 0})
        try:
            anc = {a.pid for a in pr.parents()}
        except Exception:
            anc = set()
        if tipo == 'subagentes':
            if not any(inc.get(a, (0, ''))[1] == 'subagentes' for a in anc):
                cuenta['subagentes'] += 1
        elif anc & set(inc):
            continue  # hijo de otro proceso ya incluido (lanzadores tipo venv → python real)
        elif (chat, msg) not in tareas:
            tareas.add((chat, msg))
            cuenta['procesos_fondo'] += 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--var', default='HERMES_SESSION_CHAT_ID')
    ap.add_argument('--var-mensaje', default='HERMES_SESSION_MESSAGE_ID')
    a = ap.parse_args()
    print(json.dumps(contar_por_entorno(a.var, a.var_mensaje), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
