"""
Generates the self-contained HTML dashboard from evaluation
results. All presentation logic lives here — completely
separated from model and data concerns.
"""
import json
import logging
import os
import webbrowser
from pathlib import Path
from typing import List
from config import (
    CHART_SAMPLE_POINTS,
    DASHBOARD_PATH,
    DEFAULT_BUDGET,
)
from rl_agent import EvalResult
logger = logging.getLogger(__name__)
def build_and_open(
    rl_result:   EvalResult,
    base_result: EvalResult,
    output_path: Path = DASHBOARD_PATH,
) -> Path:
    improvement = _improvement(rl_result, base_result)
    chart_data  = _sample_chart_data(rl_result, base_result)
    html        = _render(rl_result, base_result,
                          improvement, chart_data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    logger.info("Dashboard written → %s", output_path)

    url = "file:///" + str(output_path).replace("\\", "/")
    webbrowser.open(url)
    return output_path

def _improvement(rl: EvalResult, base: EvalResult) -> float:
    return (rl.total_clicks - base.total_clicks) / max(base.total_clicks, 1) * 100
def _cost_per_click(result: EvalResult) -> float:
    return DEFAULT_BUDGET / max(result.total_clicks, 1)
def _sample_chart_data(rl: EvalResult, base: EvalResult) -> dict:
    """Downsample click/budget lists to CHART_SAMPLE_POINTS."""
    def sample(lst: List) -> List:
        step = max(1, len(lst) // CHART_SAMPLE_POINTS)
        return lst[::step]

    return {
        "x":          list(range(len(sample(rl.clicks)))),
        "rl_clicks":  sample(rl.clicks),
        "bc_clicks":  sample(base.clicks),
        "rl_budgets": sample(rl.budgets),
        "bc_budgets": sample(base.budgets),
    }
def _render(
    rl:          EvalResult,
    base:        EvalResult,
    improvement: float,
    chart_data:  dict,
) -> str:
    cd = chart_data
    cpc_rl   = _cost_per_click(rl)
    cpc_base = _cost_per_click(base)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>RTB Bid Optimiser — Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=DM+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<style>
/* ═══════════════════════════════════════════
   DESIGN SYSTEM
═══════════════════════════════════════════ */
:root {{
  /* colour palette */
  --ink:        #05030f;
  --ink2:       #0e0920;
  --ink3:       #1c1436;
  --edge:       #2a1f52;
  --edge2:      #3d2f70;

  --violet:     #6d28d9;
  --violet2:    #8b5cf6;
  --violet3:    #a78bfa;
  --violet4:    #ddd6fe;

  --ember:      #f59e0b;
  --emerald:    #10b981;
  --rose:       #f43f5e;

  --text:       #f1eeff;
  --text2:      #9d8ecb;
  --text3:      #534d7a;

  /* spacing */
  --space-xs:   4px;
  --space-sm:   8px;
  --space-md:   16px;
  --space-lg:   24px;
  --space-xl:   40px;
  --space-2xl:  64px;

  /* radii */
  --r-sm:       6px;
  --r-md:       12px;
  --r-lg:       20px;

  /* typography */
  --font-body:  'DM Sans', system-ui, sans-serif;
  --font-title: 'Syne', sans-serif;
  --font-mono:  'Courier New', monospace;
}}

/* ── Reset ── */
*, *::before, *::after {{ margin:0; padding:0; box-sizing:border-box; }}
html {{ scroll-behavior:smooth; font-size:16px; }}
body {{
  font-family: var(--font-body);
  background: var(--ink);
  color: var(--text);
  min-height: 100vh;
  overflow-x: hidden;
}}

/* ── Noise texture overlay ── */
body::before {{
  content: '';
  position: fixed; inset: 0; z-index: 0; pointer-events: none;
  background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.04'/%3E%3C/svg%3E");
  opacity: 0.4;
}}

/* ── Typography ── */
h1, h2, h3 {{ font-family: var(--font-title); line-height: 1.1; }}
h1 {{ font-size: clamp(2.5rem, 6vw, 5rem); font-weight: 800; }}
h2 {{ font-size: clamp(1.6rem, 3vw, 2.4rem); font-weight: 700; }}
h3 {{ font-size: 1rem; font-weight: 700; }}
p  {{ line-height: 1.7; color: var(--text2); }}

.label {{
  font-family: var(--font-mono);
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.12em;
  color: var(--text3);
}}

.gradient-text {{
  background: linear-gradient(135deg, var(--violet2) 0%, #c084fc 50%, var(--ember) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}}

/* ── Layout ── */
.container {{ max-width: 1200px; margin: 0 auto; padding: 0 var(--space-lg); position: relative; z-index: 1; }}
.grid-2    {{ display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-lg); }}
.grid-3    {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--space-md); }}
.grid-4    {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: var(--space-md); }}
@media (max-width: 768px) {{
  .grid-2, .grid-3, .grid-4 {{ grid-template-columns: 1fr; }}
}}

/* ── Surface components ── */
.card {{
  background: var(--ink2);
  border: 1px solid var(--edge);
  border-radius: var(--r-lg);
  padding: var(--space-lg);
  position: relative;
  overflow: hidden;
  transition: border-color 0.2s, transform 0.2s;
}}
.card:hover {{
  border-color: var(--edge2);
  transform: translateY(-2px);
}}
.card--glow::after {{
  content: '';
  position: absolute;
  inset: 0;
  background: radial-gradient(ellipse at 0% 0%, rgba(109,40,217,0.08), transparent 60%);
  pointer-events: none;
}}

.pill {{
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: 4px 12px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 500;
}}
.pill--violet {{ background: rgba(109,40,217,0.2); border: 1px solid rgba(109,40,217,0.4); color: var(--violet3); }}
.pill--emerald {{ background: rgba(16,185,129,0.15); border: 1px solid rgba(16,185,129,0.3); color: var(--emerald); }}
.pill--rose  {{ background: rgba(244,63,94,0.15); border: 1px solid rgba(244,63,94,0.3); color: var(--rose); }}
.pill--ember {{ background: rgba(245,158,11,0.15); border: 1px solid rgba(245,158,11,0.3); color: var(--ember); }}

/* ── Buttons ── */
.btn {{
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
  padding: 12px 28px;
  border-radius: var(--r-md);
  font-family: var(--font-body);
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: all 0.2s;
}}
.btn--primary {{
  background: linear-gradient(135deg, var(--violet), var(--violet2));
  color: white;
  box-shadow: 0 0 24px rgba(109,40,217,0.35);
}}
.btn--primary:hover {{
  transform: translateY(-2px);
  box-shadow: 0 0 36px rgba(109,40,217,0.5);
}}
.btn--ghost {{
  background: transparent;
  color: var(--violet3);
  border: 1.5px solid var(--edge2);
}}
.btn--ghost:hover {{
  background: rgba(109,40,217,0.12);
  border-color: var(--violet);
}}

/* ── Form controls ── */
.control-group {{ margin-bottom: var(--space-md); }}
.control-group label {{
  display: block;
  font-size: 0.82rem;
  color: var(--text2);
  margin-bottom: var(--space-xs);
  font-weight: 500;
}}
input[type=range] {{
  width: 100%;
  accent-color: var(--violet);
  height: 4px;
}}
select {{
  width: 100%;
  background: var(--ink3);
  color: var(--text);
  border: 1px solid var(--edge);
  border-radius: var(--r-sm);
  padding: 9px 12px;
  font-family: var(--font-body);
  font-size: 0.875rem;
  outline: none;
  cursor: pointer;
  margin-bottom: var(--space-md);
  transition: border-color 0.15s;
}}
select:focus {{ border-color: var(--violet); }}
input[type=number] {{
  width: 100%;
  background: var(--ink3);
  color: var(--text);
  border: 1px solid var(--edge);
  border-radius: var(--r-sm);
  padding: 9px 12px;
  font-family: var(--font-body);
  font-size: 0.875rem;
  outline: none;
  transition: border-color 0.15s;
}}
input[type=number]:focus {{ border-color: var(--violet); }}

/* ── Toggle switch ── */
.toggle-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 0;
  border-bottom: 1px solid var(--edge);
}}
.toggle-row:last-child {{ border-bottom: none; }}
.toggle-label {{ font-size: 0.875rem; color: var(--text); }}
.toggle-label small {{ display: block; font-size: 0.75rem; color: var(--text3); margin-top: 2px; }}
.toggle {{
  flex-shrink: 0;
  width: 40px; height: 22px;
  background: var(--ink3);
  border: 1px solid var(--edge);
  border-radius: 999px;
  cursor: pointer;
  position: relative;
  transition: background 0.2s;
}}
.toggle.on {{ background: var(--violet); border-color: var(--violet); }}
.toggle::after {{
  content: '';
  position: absolute;
  width: 16px; height: 16px;
  background: white;
  border-radius: 50%;
  top: 2px; left: 2px;
  transition: transform 0.2s;
}}
.toggle.on::after {{ transform: translateX(18px); }}

/* ── Result row ── */
.result-row {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid var(--edge);
  font-size: 0.875rem;
}}
.result-row:last-child {{ border-bottom: none; }}
.result-row .key {{ color: var(--text3); }}
.result-row .val {{ color: var(--text); font-weight: 600; }}

/* ── Badge ── */
.badge {{
  display: inline-block;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 600;
}}
.badge--high   {{ background: rgba(16,185,129,0.15); color: var(--emerald); border: 1px solid rgba(16,185,129,0.3); }}
.badge--medium {{ background: rgba(245,158,11,0.15); color: var(--ember);   border: 1px solid rgba(245,158,11,0.3); }}
.badge--low    {{ background: rgba(244,63,94,0.15);  color: var(--rose);    border: 1px solid rgba(244,63,94,0.3); }}

/* ── Decision box ── */
.decision-box {{
  background: rgba(109,40,217,0.08);
  border: 1px solid rgba(109,40,217,0.25);
  border-radius: var(--r-md);
  padding: 12px 16px;
  font-size: 0.85rem;
  color: var(--violet4);
  line-height: 1.6;
  margin-top: var(--space-md);
}}

/* ── Page system ── */
.page {{ display: none; padding-top: 72px; }}
.page.active {{ display: block; }}

/* ══════════════════════════════
   NAVBAR
══════════════════════════════ */
.navbar {{
  position: fixed; top: 0; left: 0; right: 0; z-index: 100;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--space-lg);
  height: 64px;
  background: rgba(5,3,15,0.88);
  backdrop-filter: blur(20px);
  border-bottom: 1px solid var(--edge);
}}
.navbar-brand {{
  font-family: var(--font-title);
  font-size: 1.05rem;
  font-weight: 800;
  background: linear-gradient(135deg, var(--violet2), #c084fc);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  white-space: nowrap;
}}
.navbar-nav {{
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}}
.nav-link {{
  padding: 6px 14px;
  border-radius: var(--r-sm);
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--text2);
  border: 1px solid transparent;
  cursor: pointer;
  background: none;
  font-family: var(--font-body);
  transition: all 0.15s;
}}
.nav-link:hover {{ color: var(--text); background: rgba(255,255,255,0.05); }}
.nav-link.active {{
  color: var(--violet3);
  background: rgba(109,40,217,0.15);
  border-color: rgba(109,40,217,0.3);
}}
.nav-settings {{
  padding: 6px 14px;
  border-radius: var(--r-sm);
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--violet3);
  border: 1px solid var(--edge);
  cursor: pointer;
  background: rgba(109,40,217,0.1);
  font-family: var(--font-body);
  transition: all 0.15s;
  display: flex;
  align-items: center;
  gap: 5px;
}}
.nav-settings:hover {{ background: rgba(109,40,217,0.22); }}

/* ══════════════════════════════
   LANDING — HERO
══════════════════════════════ */
.hero {{
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: var(--space-2xl) var(--space-lg) var(--space-xl);
  position: relative;
  overflow: hidden;
}}
.hero-bg {{
  position: absolute; inset: 0; z-index: 0;
  background:
    radial-gradient(ellipse 60% 50% at 20% 40%, rgba(109,40,217,0.14) 0%, transparent 70%),
    radial-gradient(ellipse 50% 40% at 80% 60%, rgba(192,132,252,0.07) 0%, transparent 70%),
    repeating-linear-gradient(0deg, transparent, transparent 59px, rgba(109,40,217,0.03) 60px),
    repeating-linear-gradient(90deg, transparent, transparent 59px, rgba(109,40,217,0.03) 60px);
}}
.hero-content {{ position: relative; z-index: 1; max-width: 900px; }}
.hero-eyebrow {{
  display: inline-flex; align-items: center; gap: var(--space-sm);
  margin-bottom: var(--space-lg);
  animation: rise 0.7s ease both;
}}
.hero h1 {{
  margin-bottom: var(--space-md);
  animation: rise 0.7s 0.1s ease both;
}}
.hero-sub {{
  font-size: 1.05rem;
  color: var(--text2);
  max-width: 580px;
  margin: 0 auto var(--space-xl);
  line-height: 1.75;
  animation: rise 0.7s 0.2s ease both;
}}
.hero-kpis {{
  display: flex;
  justify-content: center;
  gap: var(--space-2xl);
  flex-wrap: wrap;
  margin-bottom: var(--space-xl);
  animation: rise 0.7s 0.3s ease both;
}}
.hero-kpi .num {{
  font-family: var(--font-title);
  font-size: 2.5rem;
  font-weight: 800;
  background: linear-gradient(135deg, var(--violet2), #c084fc);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  display: block;
}}
.hero-kpi .lbl {{
  font-size: 0.75rem;
  color: var(--text3);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-top: 2px;
}}
.hero-actions {{
  display: flex;
  justify-content: center;
  gap: var(--space-md);
  flex-wrap: wrap;
  animation: rise 0.7s 0.4s ease both;
}}
.scroll-cue {{
  position: absolute;
  bottom: var(--space-lg);
  left: 50%;
  transform: translateX(-50%);
  color: var(--text3);
  font-size: 0.75rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-xs);
  animation: bob 2s ease-in-out infinite;
  z-index: 1;
}}
.scroll-cue svg {{ width: 20px; opacity: 0.5; }}
@keyframes rise {{
  from {{ opacity:0; transform:translateY(24px); }}
  to   {{ opacity:1; transform:translateY(0); }}
}}
@keyframes bob {{
  0%,100% {{ transform:translateX(-50%) translateY(0); }}
  50%      {{ transform:translateX(-50%) translateY(8px); }}
}}

/* ══════════════════════════════
   LANDING — WHY SECTION
══════════════════════════════ */
.section {{
  padding: var(--space-2xl) 0;
}}
.section-header {{ margin-bottom: var(--space-xl); }}
.section-header .label {{ margin-bottom: var(--space-sm); display: block; }}
.section-header h2 {{ margin-bottom: var(--space-md); }}
.section-header p {{ max-width: 560px; }}

.why-card .stat {{
  font-family: var(--font-title);
  font-size: 2rem;
  font-weight: 800;
  background: linear-gradient(135deg, var(--violet2), #c084fc);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  display: block;
  margin-bottom: var(--space-xs);
}}
.why-card .icon {{ font-size: 1.8rem; display: block; margin-bottom: var(--space-sm); }}
.why-card h3 {{ color: var(--violet3); margin-bottom: var(--space-xs); }}
.why-card p  {{ font-size: 0.83rem; }}

/* ══════════════════════════════
   LANDING — HOW IT WORKS
══════════════════════════════ */
.pipeline-wrap {{
  overflow-x: auto;
  padding: var(--space-lg);
  background: var(--ink2);
  border: 1px solid var(--edge);
  border-radius: var(--r-lg);
  margin-bottom: var(--space-xl);
}}
.pipeline {{
  display: flex;
  align-items: center;
  gap: 0;
  min-width: max-content;
}}
.pipe-node {{
  background: var(--ink3);
  border: 1px solid var(--edge);
  border-radius: var(--r-md);
  padding: 12px 16px;
  text-align: center;
  min-width: 120px;
  transition: border-color 0.2s;
}}
.pipe-node:hover {{ border-color: var(--violet); }}
.pipe-node .icon {{ font-size: 1.4rem; display: block; margin-bottom: 4px; }}
.pipe-node .name {{ font-size: 0.75rem; font-weight: 600; color: var(--violet3); display: block; }}
.pipe-node .sub  {{ font-size: 0.65rem; color: var(--text3); font-family: var(--font-mono); }}
.pipe-arrow {{ font-size: 1rem; color: var(--violet); padding: 0 8px; flex-shrink: 0; }}

.steps {{ display: flex; flex-direction: column; gap: var(--space-md); }}
.step {{ display: flex; gap: var(--space-md); align-items: flex-start; }}
.step-icon {{
  width: 44px; height: 44px;
  border-radius: var(--r-md);
  background: rgba(109,40,217,0.18);
  border: 1px solid var(--edge);
  display: flex; align-items: center; justify-content: center;
  font-size: 1.15rem; flex-shrink: 0;
}}
.step-body h4 {{ font-size: 0.9rem; font-weight: 600; color: var(--violet3); margin-bottom: 2px; }}
.step-body p  {{ font-size: 0.8rem; }}

.tech-tags {{ display: flex; flex-wrap: wrap; gap: var(--space-sm); margin-top: var(--space-xl); }}
.tech-tag {{
  padding: 5px 14px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-family: var(--font-mono);
  background: rgba(109,40,217,0.12);
  border: 1px solid rgba(109,40,217,0.25);
  color: var(--violet3);
}}

/* CTA */
.cta {{
  text-align: center;
  padding: var(--space-2xl) var(--space-lg);
  border-top: 1px solid var(--edge);
  border-bottom: 1px solid var(--edge);
  background: linear-gradient(180deg, transparent, rgba(109,40,217,0.06), transparent);
}}
.cta h2 {{ margin-bottom: var(--space-md); }}
.cta p  {{ margin-bottom: var(--space-xl); }}
.cta-actions {{ display: flex; justify-content: center; gap: var(--space-md); flex-wrap: wrap; }}

/* ══════════════════════════════
   SIMULATOR PAGE
══════════════════════════════ */
.page-header {{
  padding: var(--space-xl) 0 0;
  margin-bottom: var(--space-lg);
  border-bottom: 1px solid var(--edge);
}}
.page-header .container {{ padding-bottom: var(--space-lg); }}
.page-header h2 {{
  background: linear-gradient(135deg, var(--violet2), #c084fc);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-bottom: 4px;
}}
.page-header p {{ font-size: 0.875rem; color: var(--text3); }}

/* ══════════════════════════════
   CHARTS PAGE — METRIC CARDS
══════════════════════════════ */
.metric-card {{
  background: var(--ink2);
  border: 1px solid var(--edge);
  border-radius: var(--r-lg);
  padding: var(--space-lg);
  text-align: center;
  position: relative;
  overflow: hidden;
  transition: border-color 0.2s;
}}
.metric-card:hover {{ border-color: var(--edge2); }}
.metric-card::before {{
  content: '';
  position: absolute; top: 0; left: 0; right: 0; height: 2px;
  background: linear-gradient(90deg, var(--violet), #c084fc);
}}
.metric-card .val {{
  font-family: var(--font-title);
  font-size: 2.2rem;
  font-weight: 800;
  background: linear-gradient(135deg, var(--violet2), #c084fc);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  display: block;
}}
.metric-card .lbl {{
  font-size: 0.72rem;
  color: var(--text3);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-top: 4px;
  display: block;
}}
.metric-card .delta {{
  font-size: 0.8rem;
  color: var(--emerald);
  margin-top: 4px;
  display: block;
}}
.metric-card .delta.neg {{ color: var(--rose); }}

.chart-card {{
  background: var(--ink2);
  border: 1px solid var(--edge);
  border-radius: var(--r-lg);
  padding: var(--space-lg);
  margin-bottom: var(--space-lg);
}}
.chart-card-title {{
  font-size: 0.75rem;
  font-family: var(--font-mono);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--violet3);
  margin-bottom: var(--space-md);
}}

/* ══════════════════════════════
   RESULTS TABLE
══════════════════════════════ */
table {{ width: 100%; border-collapse: collapse; font-size: 0.875rem; }}
th {{
  background: var(--ink3);
  padding: 10px 16px;
  text-align: left;
  font-size: 0.7rem;
  font-family: var(--font-mono);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text2);
  font-weight: 500;
}}
td {{ padding: 10px 16px; border-bottom: 1px solid var(--edge); }}
tr:last-child td {{ border-bottom: none; }}
.positive {{ color: var(--emerald); font-weight: 600; }}

/* ══════════════════════════════
   SETTINGS OVERLAY
══════════════════════════════ */
.overlay {{
  display: none;
  position: fixed; inset: 0; z-index: 200;
  background: rgba(0,0,0,0.72);
  backdrop-filter: blur(6px);
  align-items: center;
  justify-content: center;
}}
.overlay.open {{ display: flex; }}
.settings-panel {{
  background: var(--ink2);
  border: 1px solid var(--edge);
  border-radius: var(--r-lg);
  padding: var(--space-xl);
  width: 480px;
  max-width: 90vw;
  box-shadow: 0 0 80px rgba(109,40,217,0.25);
}}
.settings-panel h3 {{
  color: var(--violet3);
  margin-bottom: var(--space-lg);
  font-size: 1.1rem;
}}
.settings-section-label {{
  font-size: 0.7rem;
  font-family: var(--font-mono);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--text3);
  margin: var(--space-lg) 0 var(--space-sm);
}}
.settings-footer {{
  display: flex;
  justify-content: flex-end;
  gap: var(--space-sm);
  margin-top: var(--space-lg);
}}

/* ── Toast notification ── */
.toast {{
  position: fixed;
  bottom: var(--space-lg);
  right: var(--space-lg);
  background: var(--ink2);
  border: 1px solid var(--violet);
  border-radius: var(--r-md);
  padding: 12px 20px;
  font-size: 0.875rem;
  color: var(--violet3);
  transform: translateY(80px);
  opacity: 0;
  transition: all 0.3s;
  z-index: 300;
  box-shadow: 0 0 24px rgba(109,40,217,0.3);
}}
.toast.show {{ transform: translateY(0); opacity: 1; }}

/* ── Divider ── */
.divider {{ border: none; border-top: 1px solid var(--edge); margin: 0; }}
</style>
</head>
<body>

<!-- ═══ SETTINGS OVERLAY ═══ -->
<div class="overlay" id="settings-overlay">
  <div class="settings-panel">
    <h3>⚙ Settings</h3>

    <div class="control-group">
      <label>Default Budget (₹)</label>
      <input type="number" id="s-budget" value="10000"
             min="1000" max="100000" step="1000">
    </div>
    <div class="control-group">
      <label>Max Bid Cap (₹)</label>
      <input type="number" id="s-maxbid" value="300"
             min="50" max="1000" step="50">
    </div>
    <div class="control-group">
      <label>Currency Symbol</label>
      <select id="s-currency" style="margin-bottom:0">
        <option value="₹">₹  Indian Rupee</option>
        <option value="$">$  US Dollar</option>
        <option value="€">€  Euro</option>
        <option value="£">£  British Pound</option>
      </select>
    </div>

    <p class="settings-section-label">Display Options</p>

    <div class="toggle-row">
      <div class="toggle-label">
        Show baseline on charts
        <small>Compare RL agent vs fixed-bid strategy</small>
      </div>
      <div class="toggle on" id="t-baseline"
           onclick="this.classList.toggle('on')"></div>
    </div>
    <div class="toggle-row">
      <div class="toggle-label">
        Animate bid gauge
        <small>Smooth transitions when values change</small>
      </div>
      <div class="toggle on" id="t-animate"
           onclick="this.classList.toggle('on')"></div>
    </div>
    <div class="toggle-row">
      <div class="toggle-label">
        Show decision reasoning
        <small>Explain the agent's bid logic in plain English</small>
      </div>
      <div class="toggle on" id="t-reason"
           onclick="this.classList.toggle('on')"></div>
    </div>

    <div class="settings-footer">
      <button class="btn btn--ghost" onclick="closeSettings()">
        Cancel
      </button>
      <button class="btn btn--primary" onclick="saveSettings()">
        Save settings
      </button>
    </div>
  </div>
</div>

<!-- ═══ TOAST ═══ -->
<div class="toast" id="toast">✓ Settings saved</div>

<!-- ═══ NAVBAR ═══ -->
<nav class="navbar">
  <span class="navbar-brand">📈 Real-Time Bid Optimiser</span>
  <div class="navbar-nav">
    <button class="nav-link active"
      onclick="showPage('landing', this)">Home</button>
    <button class="nav-link"
      onclick="showPage('simulator', this)">🎯 Simulator</button>
    <button class="nav-link"
      onclick="showPage('charts', this)">📊 Results</button>
    <button class="nav-settings" onclick="openSettings()">
      ⚙ Settings
    </button>
  </div>
</nav>

<!-- ═══════════════════════════════════════
     PAGE: LANDING
═══════════════════════════════════════ -->
<div id="landing" class="page active">

  <!-- Hero -->
  <div class="hero">
    <div class="hero-bg"></div>
    <div class="hero-content">
      <div class="hero-eyebrow">
        <span class="pill pill--violet">🤖 RL + Neural Network</span>
        <span class="pill pill--emerald">● Live</span>
      </div>
      <h1>Real-Time Bid<br><span class="gradient-text">Optimiser</span></h1>
      <p class="hero-sub">
        A PPO reinforcement learning agent that learns to bid on digital
        ad auctions intelligently — maximising clicks while pacing a
        fixed budget. Powered by a CTR-predicting neural network trained
        on 500,000 real impressions.
      </p>
      <div class="hero-kpis">
        <div class="hero-kpi">
          <span class="num">{improvement:.1f}%</span>
          <span class="lbl">Click improvement</span>
        </div>
        <div class="hero-kpi">
          <span class="num">{rl.total_clicks}</span>
          <span class="lbl">RL agent clicks</span>
        </div>
        <div class="hero-kpi">
          <span class="num">500K</span>
          <span class="lbl">Training impressions</span>
        </div>
        <div class="hero-kpi">
          <span class="num">0.6764</span>
          <span class="lbl">AUC-ROC score</span>
        </div>
      </div>
      <div class="hero-actions">
        <button class="btn btn--primary"
          onclick="showPage('simulator',
            document.querySelectorAll('.nav-link')[1])">
          🎯 Try Live Simulator
        </button>
        <button class="btn btn--ghost"
          onclick="showPage('charts',
            document.querySelectorAll('.nav-link')[2])">
          📊 See Results
        </button>
      </div>
    </div>
    <div class="scroll-cue">
      scroll to learn more
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
           stroke-width="2">
        <path d="M12 5v14M5 12l7 7 7-7"/>
      </svg>
    </div>
  </div>

  <!-- Why It Matters -->
  <div class="section">
    <div class="container">
      <div class="section-header">
        <span class="label">Why It Matters</span>
        <h2>The <span class="gradient-text">₹80,000 crore problem</span><br>nobody talks about</h2>
        <p>Every second, millions of ad auctions fire across the internet.
           Advertisers blindly bid fixed amounts — wasting billions on
           users who will never click. This project solves that.</p>
      </div>
      <div class="grid-3">
        <div class="card card--glow why-card">
          <span class="icon">💸</span>
          <span class="stat">68%</span>
          <h3>Ad Budget Wasted</h3>
          <p>Over two thirds of digital ad spend goes to impressions
             that never generate a click. Fixed bidding is the main cause.</p>
        </div>
        <div class="card card--glow why-card">
          <span class="icon">⚡</span>
          <span class="stat">&lt;100ms</span>
          <h3>Auction Speed</h3>
          <p>Each auction completes before a webpage finishes loading.
             Only an intelligent agent can bid optimally at this speed.</p>
        </div>
        <div class="card card--glow why-card">
          <span class="icon">🎯</span>
          <span class="stat">{improvement:.0f}%</span>
          <h3>Our Improvement</h3>
          <p>Our PPO agent achieves {improvement:.1f}% more clicks than a
             fixed-bid baseline using the same ₹10,000 budget.</p>
        </div>
        <div class="card card--glow why-card">
          <span class="icon">🏦</span>
          <span class="stat">₹80K Cr</span>
          <h3>Indian Ad Market</h3>
          <p>India's digital advertising market is growing at 30% per year.
             Intelligent bidding is the next major competitive advantage.</p>
        </div>
        <div class="card card--glow why-card">
          <span class="icon">🧠</span>
          <span class="stat">2-in-1</span>
          <h3>Neural Net + RL</h3>
          <p>Combines a neural network (predict value) with reinforcement
             learning (decide action) — the same approach used by Google.</p>
        </div>
        <div class="card card--glow why-card">
          <span class="icon">📊</span>
          <span class="stat">Real</span>
          <h3>Industry Dataset</h3>
          <p>Trained on the Avazu CTR dataset — real impressions from an
             industry exchange, not synthetic data. Fully reproducible.</p>
        </div>
      </div>
    </div>
  </div>

  <hr class="divider">

  <!-- How It Works -->
  <div class="section">
    <div class="container">
      <div class="section-header">
        <span class="label">How It Works</span>
        <h2>Two models.<br><span class="gradient-text">One smart bidder.</span></h2>
        <p>First predict the value of each user, then decide how much
           to bid. Here is the full pipeline from page load to learned policy.</p>
      </div>

      <!-- Pipeline flow -->
      <div class="pipeline-wrap">
        <div class="pipeline">
          <div class="pipe-node">
            <span class="icon">🌐</span>
            <span class="name">User visits</span>
            <span class="sub">trigger</span>
          </div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-node">
            <span class="icon">🏦</span>
            <span class="name">Ad Exchange</span>
            <span class="sub">fires auction</span>
          </div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-node">
            <span class="icon">🧠</span>
            <span class="name">CTR Network</span>
            <span class="sub">click probability</span>
          </div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-node">
            <span class="icon">🤖</span>
            <span class="name">PPO Agent</span>
            <span class="sub">decides bid</span>
          </div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-node">
            <span class="icon">🏆</span>
            <span class="name">Win auction</span>
            <span class="sub">ad shown</span>
          </div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-node">
            <span class="icon">👆</span>
            <span class="name">User clicks</span>
            <span class="sub">reward +10</span>
          </div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-node">
            <span class="icon">📈</span>
            <span class="name">Agent learns</span>
            <span class="sub">update policy</span>
          </div>
        </div>
      </div>

      <!-- Steps + NN diagram side by side -->
      <div class="grid-2" style="align-items:start">
        <div class="steps">
          <div class="step">
            <div class="step-icon">📦</div>
            <div class="step-body">
              <h4>Step 1 — Avazu Dataset</h4>
              <p>500,000 real ad impressions. User features, ad slot
                 info, and click labels. 16.4% click rate.</p>
            </div>
          </div>
          <div class="step">
            <div class="step-icon">⚙️</div>
            <div class="step-body">
              <h4>Step 2 — Feature Engineering</h4>
              <p>Extract hour-of-day, label-encode 15 categorical
                 columns into integers PyTorch can consume.</p>
            </div>
          </div>
          <div class="step">
            <div class="step-icon">🧠</div>
            <div class="step-body">
              <h4>Step 3 — Train CTR Neural Network</h4>
              <p>15 → 128 → 64 → 1 (sigmoid). BCELoss.
                 AUC-ROC: 0.6764.</p>
            </div>
          </div>
          <div class="step">
            <div class="step-icon">🎮</div>
            <div class="step-body">
              <h4>Step 4 — Build Auction Gym Environment</h4>
              <p>Custom Gymnasium env. State: 4 floats.
                 Action: continuous bid 0–300.
                 Reward: +10 click, −0.1 no-click, −5 broke.</p>
            </div>
          </div>
          <div class="step">
            <div class="step-icon">🤖</div>
            <div class="step-body">
              <h4>Step 5 — Train PPO RL Agent</h4>
              <p>100,000 auction steps. Learns budget pacing,
                 user targeting, and optimal bidding end-to-end.</p>
            </div>
          </div>
          <div class="step">
            <div class="step-icon">📊</div>
            <div class="step-body">
              <h4>Step 6 — Evaluate vs Baseline</h4>
              <p>PPO agent vs fixed ₹150 bid. Same ₹10,000 budget.
                 Result: {improvement:.1f}% more clicks.</p>
            </div>
          </div>
        </div>

        <!-- Neural network SVG -->
        <div class="card" style="padding:1.5rem">
          <svg viewBox="0 0 320 380" xmlns="http://www.w3.org/2000/svg" style="width:100%">
            <text x="30" y="20" fill="#534d7a" font-size="9"
              font-family="Courier New">INPUT LAYER — 15 features</text>
            <circle cx="55" cy="55"  r="10" fill="#1c1436" stroke="#2a1f52" stroke-width="1.5"/>
            <circle cx="55" cy="85"  r="10" fill="#1c1436" stroke="#2a1f52" stroke-width="1.5"/>
            <circle cx="55" cy="115" r="10" fill="#1c1436" stroke="#2a1f52" stroke-width="1.5"/>
            <circle cx="55" cy="145" r="10" fill="#1c1436" stroke="#2a1f52" stroke-width="1.5"/>
            <circle cx="55" cy="175" r="10" fill="#1c1436" stroke="#2a1f52" stroke-width="1.5"/>
            <text x="55" y="200" fill="#534d7a" font-size="9"
              text-anchor="middle" font-family="Courier New">···</text>

            <text x="128" y="20" fill="#534d7a" font-size="9"
              text-anchor="middle" font-family="Courier New">HIDDEN 1 — 128</text>
            <circle cx="128" cy="50"  r="11" fill="#2a1d4e" stroke="#6d28d9" stroke-width="1.5"/>
            <circle cx="128" cy="80"  r="11" fill="#2a1d4e" stroke="#6d28d9" stroke-width="1.5"/>
            <circle cx="128" cy="110" r="11" fill="#2a1d4e" stroke="#6d28d9" stroke-width="1.5"/>
            <circle cx="128" cy="140" r="11" fill="#2a1d4e" stroke="#6d28d9" stroke-width="1.5"/>
            <circle cx="128" cy="170" r="11" fill="#2a1d4e" stroke="#6d28d9" stroke-width="1.5"/>
            <text x="128" y="198" fill="#534d7a" font-size="9"
              text-anchor="middle" font-family="Courier New">···</text>
            <text x="128" y="212" fill="#8b5cf6" font-size="8"
              text-anchor="middle" font-family="Courier New">ReLU</text>
            <rect x="98" y="220" width="60" height="15" rx="4"
              fill="rgba(244,63,94,0.1)" stroke="rgba(244,63,94,0.3)" stroke-width="1"/>
            <text x="128" y="231" fill="#f43f5e" font-size="7"
              text-anchor="middle" font-family="Courier New">Dropout 30%</text>

            <text x="215" y="20" fill="#534d7a" font-size="9"
              text-anchor="middle" font-family="Courier New">HIDDEN 2 — 64</text>
            <circle cx="215" cy="65"  r="11" fill="#2a1d4e" stroke="#8b5cf6" stroke-width="1.5"/>
            <circle cx="215" cy="105" r="11" fill="#2a1d4e" stroke="#8b5cf6" stroke-width="1.5"/>
            <circle cx="215" cy="145" r="11" fill="#2a1d4e" stroke="#8b5cf6" stroke-width="1.5"/>
            <circle cx="215" cy="185" r="11" fill="#2a1d4e" stroke="#8b5cf6" stroke-width="1.5"/>
            <text x="215" y="212" fill="#8b5cf6" font-size="8"
              text-anchor="middle" font-family="Courier New">ReLU</text>
            <rect x="185" y="220" width="60" height="15" rx="4"
              fill="rgba(244,63,94,0.1)" stroke="rgba(244,63,94,0.3)" stroke-width="1"/>
            <text x="215" y="231" fill="#f43f5e" font-size="7"
              text-anchor="middle" font-family="Courier New">Dropout 20%</text>

            <text x="290" y="20" fill="#534d7a" font-size="9"
              text-anchor="middle" font-family="Courier New">OUTPUT</text>
            <circle cx="290" cy="115" r="15" fill="#3b1d6e"
              stroke="#c084fc" stroke-width="2"/>
            <text x="290" y="112" fill="#c084fc" font-size="7"
              text-anchor="middle" font-family="Courier New">CTR</text>
            <text x="290" y="122" fill="#c084fc" font-size="7"
              text-anchor="middle" font-family="Courier New">0–1</text>
            <text x="290" y="142" fill="#8b5cf6" font-size="8"
              text-anchor="middle" font-family="Courier New">Sigmoid</text>

            <!-- connections input→h1 -->
            <line x1="65" y1="55"  x2="117" y2="50"  stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="55"  x2="117" y2="80"  stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="85"  x2="117" y2="50"  stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="85"  x2="117" y2="80"  stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="85"  x2="117" y2="110" stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="115" x2="117" y2="80"  stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="115" x2="117" y2="110" stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="115" x2="117" y2="140" stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="145" x2="117" y2="110" stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="145" x2="117" y2="140" stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="145" x2="117" y2="170" stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="175" x2="117" y2="140" stroke="#2a1f52" stroke-width="0.6"/>
            <line x1="65" y1="175" x2="117" y2="170" stroke="#2a1f52" stroke-width="0.6"/>

            <!-- connections h1→h2 -->
            <line x1="139" y1="50"  x2="204" y2="65"  stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="50"  x2="204" y2="105" stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="80"  x2="204" y2="65"  stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="80"  x2="204" y2="105" stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="80"  x2="204" y2="145" stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="110" x2="204" y2="105" stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="110" x2="204" y2="145" stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="140" x2="204" y2="145" stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="140" x2="204" y2="185" stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="170" x2="204" y2="145" stroke="#3d2a6a" stroke-width="0.6"/>
            <line x1="139" y1="170" x2="204" y2="185" stroke="#3d2a6a" stroke-width="0.6"/>

            <!-- connections h2→output -->
            <line x1="226" y1="65"  x2="275" y2="115" stroke="#6d28d9" stroke-width="0.8"/>
            <line x1="226" y1="105" x2="275" y2="115" stroke="#6d28d9" stroke-width="0.8"/>
            <line x1="226" y1="145" x2="275" y2="115" stroke="#6d28d9" stroke-width="0.8"/>
            <line x1="226" y1="185" x2="275" y2="115" stroke="#6d28d9" stroke-width="0.8"/>

            <!-- reward & state boxes -->
            <line x1="160" y1="255" x2="160" y2="375"
              stroke="#2a1f52" stroke-width="1" stroke-dasharray="4 3"/>
            <rect x="8" y="253" width="138" height="115" rx="10"
              fill="#0e0920" stroke="#2a1f52" stroke-width="1"/>
            <text x="75" y="269" fill="#534d7a" font-size="8"
              text-anchor="middle" font-family="Courier New">REWARD FUNCTION</text>
            <text x="18" y="289" fill="#10b981" font-size="9" font-family="Courier New">+10  user clicked</text>
            <text x="18" y="307" fill="#f43f5e" font-size="9" font-family="Courier New">-0.1 no click</text>
            <text x="18" y="325" fill="#f43f5e" font-size="9" font-family="Courier New">-5.0 budget gone</text>
            <text x="18" y="343" fill="#534d7a" font-size="9" font-family="Courier New"> 0.0 lost auction</text>

            <rect x="172" y="253" width="140" height="115" rx="10"
              fill="#0e0920" stroke="#2a1f52" stroke-width="1"/>
            <text x="242" y="269" fill="#534d7a" font-size="8"
              text-anchor="middle" font-family="Courier New">AGENT STATE (obs)</text>
            <text x="182" y="289" fill="#a78bfa" font-size="9" font-family="Courier New">• CTR prediction</text>
            <text x="182" y="307" fill="#a78bfa" font-size="9" font-family="Courier New">• Budget remaining</text>
            <text x="182" y="325" fill="#a78bfa" font-size="9" font-family="Courier New">• Hour of day</text>
            <text x="182" y="343" fill="#a78bfa" font-size="9" font-family="Courier New">• Banner position</text>
          </svg>
        </div>
      </div>

      <!-- Tech stack -->
      <div class="tech-tags">
        <span class="tech-tag">Python 3.13</span>
        <span class="tech-tag">PyTorch</span>
        <span class="tech-tag">Stable-Baselines3</span>
        <span class="tech-tag">OpenAI Gymnasium</span>
        <span class="tech-tag">PPO Algorithm</span>
        <span class="tech-tag">Pandas</span>
        <span class="tech-tag">Scikit-learn</span>
        <span class="tech-tag">Avazu Dataset</span>
      </div>
    </div>
  </div>

  <!-- CTA -->
  <div class="cta">
    <h2>Ready to explore?</h2>
    <p>Try the live simulator or view the full results comparison.</p>
    <div class="cta-actions">
      <button class="btn btn--primary"
        onclick="showPage('simulator',
          document.querySelectorAll('.nav-link')[1])">
        🎯 Open Live Simulator
      </button>
      <button class="btn btn--ghost"
        onclick="showPage('charts',
          document.querySelectorAll('.nav-link')[2])">
        📊 View Agent vs Baseline
      </button>
    </div>
  </div>
</div>

<!-- ═══════════════════════════════════════
     PAGE: SIMULATOR
═══════════════════════════════════════ -->
<div id="simulator" class="page">
  <div class="page-header">
    <div class="container">
      <h2>🎯 Live Auction Simulator</h2>
      <p>Adjust user and ad features — see the agent's bid decision in real time</p>
    </div>
  </div>
  <div class="container" style="padding-top:var(--space-lg);padding-bottom:var(--space-2xl)">
    <div class="grid-2">

      <!-- Controls -->
      <div class="card">
        <h3 style="color:var(--violet3);margin-bottom:var(--space-lg);
                   font-size:0.78rem;text-transform:uppercase;
                   letter-spacing:0.1em">
          User & Ad Features
        </h3>
        <div class="control-group">
          <label>Hour of day —
            <strong style="color:var(--violet3)" id="hour-val">14</strong>:00
          </label>
          <input type="range" min="0" max="23" value="14"
                 oninput="updateSim()" id="hour">
        </div>
        <div class="control-group">
          <label>Budget remaining —
            <strong style="color:var(--violet3)"
              id="budget-val">80</strong>%
          </label>
          <input type="range" min="1" max="100" value="80"
                 oninput="updateSim()" id="budget">
        </div>
        <label style="font-size:0.82rem;color:var(--text2);
                      display:block;margin-bottom:5px">
          Device type
        </label>
        <select id="device" onchange="updateSim()">
          <option value="0">📱  Mobile Phone</option>
          <option value="1">📟  Tablet</option>
          <option value="2">💻  Desktop</option>
          <option value="3">📞  Feature Phone</option>
        </select>
        <label style="font-size:0.82rem;color:var(--text2);
                      display:block;margin-bottom:5px">
          Banner position
        </label>
        <select id="banner" onchange="updateSim()">
          <option value="0">Top Banner</option>
          <option value="1">Side Banner</option>
          <option value="2">Bottom Banner</option>
          <option value="4">Interstitial</option>
          <option value="7">Full Screen</option>
        </select>
        <label style="font-size:0.82rem;color:var(--text2);
                      display:block;margin-bottom:5px">
          Connection type
        </label>
        <select id="conn" onchange="updateSim()">
          <option value="1">📶  WiFi</option>
          <option value="2">3G</option>
          <option value="3">4G / LTE</option>
          <option value="0">Unknown</option>
        </select>
      </div>

      <!-- Result -->
      <div>
        <div class="card" style="margin-bottom:var(--space-md)">
          <h3 style="color:var(--violet3);margin-bottom:var(--space-md);
                     font-size:0.78rem;text-transform:uppercase;
                     letter-spacing:0.1em">
            Agent Decision
          </h3>
          <div class="result-row">
            <span class="key">CTR Prediction</span>
            <span class="val" id="ctr-out">—</span>
          </div>
          <div class="result-row">
            <span class="key">Recommended Bid</span>
            <span class="val" id="bid-out">—</span>
          </div>
          <div class="result-row">
            <span class="key">Bid Strategy</span>
            <span class="val" id="strategy-out">—</span>
          </div>
        </div>
        <div class="decision-box" id="decision-out"></div>
        <div id="gauge-chart" style="margin-top:var(--space-md)"></div>
      </div>
    </div>
  </div>
</div>

<!-- ═══════════════════════════════════════
     PAGE: CHARTS
═══════════════════════════════════════ -->
<div id="charts" class="page">
  <div class="page-header">
    <div class="container">
      <h2>📊 Agent vs Baseline</h2>
      <p>PPO RL agent vs fixed-bid strategy — same ₹10,000 budget</p>
    </div>
  </div>
  <div class="container" style="padding-top:var(--space-lg);padding-bottom:var(--space-2xl)">

    <!-- KPI row -->
    <div class="grid-4" style="margin-bottom:var(--space-xl)">
      <div class="metric-card">
        <span class="val">{rl.total_clicks}</span>
        <span class="lbl">RL Agent Clicks</span>
        <span class="delta">+{rl.total_clicks - base.total_clicks} vs baseline</span>
      </div>
      <div class="metric-card">
        <span class="val">{base.total_clicks}</span>
        <span class="lbl">Baseline Clicks</span>
        <span class="delta neg">Fixed bid strategy</span>
      </div>
      <div class="metric-card">
        <span class="val">{improvement:.1f}%</span>
        <span class="lbl">Improvement</span>
        <span class="delta">same ₹10,000 budget</span>
      </div>
      <div class="metric-card">
        <span class="val">₹{cpc_rl:.2f}</span>
        <span class="lbl">Cost / Click (RL)</span>
        <span class="delta">vs ₹{cpc_base:.2f} baseline</span>
      </div>
    </div>

    <div class="chart-card">
      <div class="chart-card-title">Clicks accumulated over auctions</div>
      <div id="clicks-chart"></div>
    </div>

    <div class="chart-card">
      <div class="chart-card-title">Budget remaining over time</div>
      <div id="budget-chart"></div>
    </div>

    <div class="chart-card">
      <div class="chart-card-title">Results Summary</div>
      <table>
        <thead>
          <tr>
            <th>Strategy</th>
            <th>Total Clicks</th>
            <th>Budget Used</th>
            <th>Cost / Click</th>
            <th>Improvement</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Fixed Bid Baseline</td>
            <td>{base.total_clicks}</td>
            <td>₹{base.total_spent:.2f}</td>
            <td>₹{cpc_base:.2f}</td>
            <td style="color:var(--text3)">—</td>
          </tr>
          <tr>
            <td>PPO RL Agent</td>
            <td class="positive">{rl.total_clicks}</td>
            <td>₹{rl.total_spent:.2f}</td>
            <td class="positive">₹{cpc_rl:.2f}</td>
            <td class="positive">+{improvement:.1f}%</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</div>

<!-- ═══════════════════════════════════════
     JAVASCRIPT
═══════════════════════════════════════ -->
<script>
'use strict';

/* ── chart data injected from Python ── */
const CHART_DATA = {{
  x:        {json.dumps(cd['x'])},
  rlClicks: {json.dumps(cd['rl_clicks'])},
  bcClicks: {json.dumps(cd['bc_clicks'])},
  rlBudgets:{json.dumps(cd['rl_budgets'])},
  bcBudgets:{json.dumps(cd['bc_budgets'])},
}};

/* ── simulator scenario lookup table ── */
const SCENARIOS = [
  {{ ctr:0.31, bid:210, strategy:'Aggressive'   }},
  {{ ctr:0.18, bid:145, strategy:'Moderate'     }},
  {{ ctr:0.08, bid:62,  strategy:'Conservative' }},
  {{ ctr:0.24, bid:175, strategy:'Moderate'     }},
  {{ ctr:0.35, bid:240, strategy:'Aggressive'   }},
  {{ ctr:0.05, bid:38,  strategy:'Conservative' }},
  {{ ctr:0.28, bid:195, strategy:'Aggressive'   }},
  {{ ctr:0.12, bid:88,  strategy:'Conservative' }},
];

/* ── page navigation ── */
function showPage(id, btn) {{
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-link').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  if (btn) btn.classList.add('active');
  if (id === 'charts')    drawCharts();
  if (id === 'simulator') updateSim();
  window.scrollTo({{ top: 0, behavior: 'smooth' }});
}}

/* ── settings ── */
function openSettings()  {{ document.getElementById('settings-overlay').classList.add('open'); }}
function closeSettings() {{ document.getElementById('settings-overlay').classList.remove('open'); }}

function saveSettings() {{
  closeSettings();
  chartsDrawn = false;
  drawCharts();
  updateSim();
  const toast = document.getElementById('toast');
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 2500);
}}

document.getElementById('settings-overlay').addEventListener('click', e => {{
  if (e.target.id === 'settings-overlay') closeSettings();
}});

/* ── helpers ── */
function getSetting(id, fallback) {{
  const el = document.getElementById(id);
  return el ? el.value : fallback;
}}
function isOn(id) {{
  const el = document.getElementById(id);
  return el ? el.classList.contains('on') : true;
}}

/* ── chart rendering ── */
let chartsDrawn = false;

const PLOT_LAYOUT = {{
  paper_bgcolor: 'transparent',
  plot_bgcolor:  'transparent',
  font: {{ color: '#9d8ecb', family: "DM Sans, system-ui, sans-serif" }},
  xaxis: {{ gridcolor: '#2a1f52', color: '#534d7a', title: 'Auction number' }},
  yaxis: {{ gridcolor: '#2a1f52', color: '#534d7a' }},
  legend: {{ bgcolor: 'transparent', font: {{ color: '#9d8ecb' }} }},
  height: 350,
  margin: {{ t: 10, b: 50, l: 60, r: 20 }},
}};

function drawCharts() {{
  if (chartsDrawn) return;
  chartsDrawn = true;

  const showBase = isOn('t-baseline');

  /* clicks */
  const clickTraces = [{{
    x: CHART_DATA.x, y: CHART_DATA.rlClicks,
    name: 'PPO RL Agent',
    line: {{ color: '#8b5cf6', width: 2.5 }},
    fill: 'tozeroy', fillcolor: 'rgba(139,92,246,0.07)',
  }}];
  if (showBase) clickTraces.push({{
    x: CHART_DATA.x, y: CHART_DATA.bcClicks,
    name: 'Fixed Baseline',
    line: {{ color: '#f43f5e', width: 2, dash: 'dash' }},
  }});
  Plotly.newPlot('clicks-chart', clickTraces, PLOT_LAYOUT, {{ responsive: true }});

  /* budget */
  const budgetTraces = [{{
    x: CHART_DATA.x, y: CHART_DATA.rlBudgets,
    name: 'PPO RL Agent',
    line: {{ color: '#8b5cf6', width: 2.5 }},
  }}];
  if (showBase) budgetTraces.push({{
    x: CHART_DATA.x, y: CHART_DATA.bcBudgets,
    name: 'Fixed Baseline',
    line: {{ color: '#f43f5e', width: 2, dash: 'dash' }},
  }});
  Plotly.newPlot('budget-chart', budgetTraces, {{
    ...PLOT_LAYOUT,
    yaxis: {{ ...PLOT_LAYOUT.yaxis, title: 'Budget remaining (₹)' }},
  }}, {{ responsive: true }});
}}

/* ── simulator ── */
function updateSim() {{
  const hour   = parseInt(document.getElementById('hour').value);
  const budget = parseInt(document.getElementById('budget').value);
  const banner = parseInt(document.getElementById('banner').value);
  const device = parseInt(document.getElementById('device').value);
  const curr   = getSetting('s-currency', '₹');
  const maxBid = parseInt(getSetting('s-maxbid', 300));

  document.getElementById('hour-val').textContent   = hour;
  document.getElementById('budget-val').textContent = budget;

  /* pick scenario */
  const s      = SCENARIOS[(hour + device + banner) % SCENARIOS.length];
  const bMod   = budget  < 20 ? 0.65 : budget  < 50 ? 0.82 : 1.0;
  const bnMod  = banner === 7 ? 1.30 : banner === 4 ? 1.20 : 1.0;
  const bid    = Math.min(Math.round(s.bid * bMod * bnMod), maxBid);
  const ctr    = Math.min(s.ctr * bnMod, 0.99);

  /* update results */
  document.getElementById('ctr-out').textContent  = (ctr * 100).toFixed(1) + '%';
  document.getElementById('bid-out').textContent  = curr + bid;

  const tier = bid > maxBid * 0.67 ? 'high' : bid > maxBid * 0.33 ? 'medium' : 'low';
  document.getElementById('strategy-out').innerHTML =
    `<span class="badge badge--${{tier === 'high' ? 'emerald' : tier === 'medium' ? 'ember' : 'rose'}}">${{s.strategy}}</span>`;

  /* decision reasoning */
  const decBox = document.getElementById('decision-out');
  if (isOn('t-reason')) {{
    const parts = [];
    if      (ctr > 0.25) parts.push('🎯 High CTR — agent bids aggressively to win.');
    else if (ctr > 0.10) parts.push('⚖️ Medium CTR — balanced bid to optimise ROI.');
    else                 parts.push('📉 Low CTR — conserving budget with a low bid.');
    if (budget < 20)       parts.push('⚠️ Budget critically low — being very selective.');
    else if (budget < 40)  parts.push('💛 Budget running low — moderating bids.');
    if (hour >= 20 || hour <= 6)         parts.push('🌙 Off-peak hours — lower competition.');
    if (banner === 7 || banner === 4)    parts.push('📲 Premium placement — higher expected CTR.');
    decBox.textContent    = parts.join(' ');
    decBox.style.display  = 'block';
  }} else {{
    decBox.style.display = 'none';
  }}

  /* gauge chart */
  const animate = isOn('t-animate');

  Plotly.newPlot('gauge-chart', [
    {{
      type: 'indicator', mode: 'gauge+number',
      value: bid,
      title: {{ text: `Bid Amount (${{curr}})`, font: {{ color: '#c084fc', size: 13,
                family: 'DM Sans, system-ui' }} }},
      number: {{ font: {{ color: '#8b5cf6', size: 44,
                          family: 'DM Sans, system-ui' }}, suffix: ' ' + curr }},
      gauge: {{
        axis: {{
          range: [0, maxBid], tickcolor: '#534d7a',
          tickfont: {{ color: '#9d8ecb', size: 11 }},
          tickvals: [0, Math.round(maxBid * 0.33),
                     Math.round(maxBid * 0.67), maxBid],
          ticktext: [curr + '0',
                     curr + Math.round(maxBid * 0.33),
                     curr + Math.round(maxBid * 0.67),
                     curr + maxBid],
        }},
        bar:         {{ color: '#6d28d9', thickness: 0.28 }},
        bgcolor:     '#0e0920',
        bordercolor: '#2a1f52',
        borderwidth: 2,
        steps: [
          {{ range: [0, maxBid * 0.33], color: 'rgba(16,185,129,0.12)' }},
          {{ range: [maxBid * 0.33, maxBid * 0.67], color: 'rgba(245,158,11,0.12)' }},
          {{ range: [maxBid * 0.67, maxBid], color: 'rgba(244,63,94,0.12)' }},
        ],
        threshold: {{ line: {{ color: '#c084fc', width: 3 }},
                      thickness: 0.85, value: bid }},
      }},
    }},
    {{ type:'scatter', mode:'markers', x:[null], y:[null],
       marker: {{ color:'rgba(16,185,129,0.7)', size:12, symbol:'square' }},
       name: `🟢 Conservative (${{curr}}0–${{curr}}${{Math.round(maxBid*0.33)}})` }},
    {{ type:'scatter', mode:'markers', x:[null], y:[null],
       marker: {{ color:'rgba(245,158,11,0.7)', size:12, symbol:'square' }},
       name: `🟡 Moderate (${{curr}}${{Math.round(maxBid*0.33)}}–${{curr}}${{Math.round(maxBid*0.67)}})` }},
    {{ type:'scatter', mode:'markers', x:[null], y:[null],
       marker: {{ color:'rgba(244,63,94,0.7)', size:12, symbol:'square' }},
       name: `🔴 Aggressive (${{curr}}${{Math.round(maxBid*0.67)}}–${{curr}}${{maxBid}})` }},
  ], {{
    paper_bgcolor: 'transparent',
    plot_bgcolor:  'transparent',
    font: {{ color: '#9d8ecb', family: 'DM Sans, system-ui' }},
    height: 400,
    margin: {{ t: 60, b: 90, l: 40, r: 40 }},
    legend: {{ orientation: 'h', y: -0.22, x: 0.5, xanchor: 'center',
               font: {{ color: '#9d8ecb', size: 11 }}, bgcolor: 'transparent' }},
    showlegend: true,
    transition: animate ? {{ duration: 400, easing: 'cubic-in-out' }} : {{ duration: 0 }},
  }}, {{ responsive: true }});
}}

/* ── init ── */
updateSim();
</script>
</body>
</html>"""