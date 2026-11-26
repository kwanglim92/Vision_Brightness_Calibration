import os
import sys

# 저장소가 __pycache__/*.pyc 를 추적한다 — 테스트 실행이 추적 파일을 바꾸지 않게 바이트코드를 쓰지 않는다.
sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
