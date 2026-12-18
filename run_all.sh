#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/src"
python c1_audit.py
python c2_b1_classical.py
python b2_error_analysis.py
python a3_drift.py
python c3_llm_router.py
python c5_gate.py
python b3_reply.py
python a1_a2_attacks.py
python c4_compare.py
python bonus_hybrid.py
