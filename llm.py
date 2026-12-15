"""Claude Code(`claude -p`)를 구독 토큰으로 호출한다. API 키 결제가 필요 없다.

Actions에서는 CLAUDE_CODE_OAUTH_TOKEN(`claude setup-token`으로 발급)을 쓴다.
ANTHROPIC_API_KEY가 있으면 그쪽이 우선하므로 넣지 않는다.
"""
import json
import subprocess
import tempfile
from pathlib import Path

MODEL = "haiku"
ROOT = Path(__file__).parent


def run(cmd, prompt):
    out = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                         encoding="utf-8", cwd=ROOT, timeout=600)
    try:
        r = json.loads(out.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude 실행 실패 ({out.returncode}): {out.stderr or out.stdout}")
    if r.get("is_error") or r.get("subtype") != "success":
        raise RuntimeError(f"claude 응답 오류: {r.get('subtype')} {r.get('result')}")
    return r


def command(system=None, schema=None, image=False):
    cmd = ["claude", "-p", "--model", MODEL, "--output-format", "json",
           "--tools", "Read" if image else "", "--max-turns", "4"]
    if image:
        cmd += ["--allowedTools", "Read"]
    if system:
        cmd += ["--system-prompt", system]
    if schema:
        cmd += ["--json-schema", json.dumps(schema)]
    return cmd


def ask(prompt, system=None, schema=None, image: bytes = None, suffix=".png"):
    """텍스트를 돌려준다. schema가 있으면 그 형식의 dict를 돌려준다."""
    if image is None:
        r = run(command(system, schema), prompt)
    else:
        # Read 도구는 작업 폴더 안 파일만 묻지 않고 읽는다.
        with tempfile.NamedTemporaryFile(suffix=suffix, dir=ROOT, delete=False) as f:
            f.write(image)
        try:
            r = run(command(system, schema, image=True),
                    f"먼저 Read 도구로 이미지 {Path(f.name).name} 를 읽는다.\n\n{prompt}")
        finally:
            Path(f.name).unlink()
    if schema:
        if "structured_output" not in r:
            raise RuntimeError(f"구조화 출력이 없다: {r.get('result')}")
        return r["structured_output"]
    return (r.get("result") or "").strip()
