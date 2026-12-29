import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.api_client import api, APIConnectionError
from monitoring.demo_data import (
    DATA_LABEL, anomalies, dependencies, incidents, investigations,
    services, time_series,
)


st.set_page_config(page_title="MicroSleuth AI", page_icon="MS", layout="wide")

VIOLET = "#9B87F5"
LAVENDER = "#C4B5FD"
PURPLE = "#7C3AED"
GREEN = "#34D399"
AMBER = "#FBBF24"
RED = "#FB7185"
DARK = "#090812"
PANEL = "#151225"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&display=swap');
:root { --violet:#9B87F5; --lavender:#C4B5FD; --panel:#151225; }
html, body, [class*="css"] { font-family:'IBM Plex Sans',sans-serif; }
.stApp { background: radial-gradient(circle at 85% 0%, #20143b 0, #090812 34%, #07070d 100%); }
[header][data-testid="stHeader"] { background:rgba(9,8,18,.72); backdrop-filter:blur(14px); }
[data-testid="stSidebar"] { width:292px; background:#08070e; border-right:1px solid #2a2440; box-shadow:18px 0 50px rgba(0,0,0,.22); }
[data-testid="stSidebarContent"] { padding:1.35rem 1.05rem 1.5rem; }
[data-testid="stSidebar"] [data-testid="stHeading"], [data-testid="stSidebar"] h2 { letter-spacing:-.025em; }
[data-testid="stSidebar"] [role="radiogroup"] { gap:.42rem; }
[data-testid="stSidebar"] [role="radiogroup"] > label {
  position:relative; min-height:46px; box-sizing:border-box; width:100%; margin:0!important;
  display:flex!important; align-items:center; gap:.78rem; padding:.72rem .82rem!important;
  border:1px solid #29243d; border-radius:13px; background:linear-gradient(145deg,#171326,#100e1b);
  box-shadow:0 7px 18px rgba(0,0,0,.16); color:#aaa5b9!important;
  transition:transform .18s ease, border-color .18s ease, background .18s ease, box-shadow .18s ease;
  cursor:pointer;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:hover {
  transform:translateX(3px); border-color:#625187; background:linear-gradient(145deg,#21183a,#151124);
  box-shadow:0 9px 22px rgba(83,57,129,.18); color:#f1edff!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked),
[data-testid="stSidebar"] [role="radiogroup"] > label[data-baseweb="radio"]:has([aria-checked="true"]) {
  border-color:#b39af7; background:linear-gradient(100deg,#6845b8 0%,#40286f 58%,#291d49 100%);
  color:#fff!important; box-shadow:0 10px 26px rgba(91,63,153,.32), inset 0 1px rgba(255,255,255,.08);
}
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked)::after,
[data-testid="stSidebar"] [role="radiogroup"] > label[data-baseweb="radio"]:has([aria-checked="true"])::after {
  content:""; position:absolute; left:-1px; top:9px; bottom:9px; width:3px; border-radius:999px; background:#dfd5ff;
  box-shadow:0 0 10px #c4b5fd;
}
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child { display:none!important; }
[data-testid="stSidebar"] [role="radiogroup"] > div > div:first-child,
[data-testid="stSidebar"] [role="radiogroup"] label > div:not(:last-child),
[data-testid="stSidebar"] [role="radiogroup"] label > span,
[data-testid="stSidebar"] [role="radiogroup"] div[role="radio"] {
  display:none!important;
  width:0!important; height:0!important; min-width:0!important; min-height:0!important;
  opacity:0!important; visibility:hidden!important;
}
[data-testid="stSidebar"] [role="radiogroup"] input,
[data-testid="stSidebar"] [role="radiogroup"] [role="radio"],
[data-testid="stSidebar"] [role="radiogroup"] > label [role="radio"] {
  position:absolute!important; width:0!important; height:0!important; opacity:0!important;
  pointer-events:none!important; overflow:hidden!important;
  -webkit-appearance:none!important; appearance:none!important; border:0!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > label p {
  margin:0!important; font-size:.86rem!important; font-weight:600!important; letter-spacing:.005em;
  white-space:nowrap;
}
[data-testid="stSidebar"] [role="radiogroup"] > label::before {
  content:""; flex:0 0 18px; width:18px; height:18px;
  background:#c4b5fd; opacity:.92;
  -webkit-mask-position:center; mask-position:center;
  -webkit-mask-repeat:no-repeat; mask-repeat:no-repeat;
  -webkit-mask-size:contain; mask-size:contain;
  transition:transform .18s ease, background .18s ease;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:hover::before { transform:scale(1.08); background:#ede9fe; }
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(1)::before {
  -webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect width='7' height='9' x='3' y='3' rx='1'/%3E%3Crect width='7' height='5' x='14' y='3' rx='1'/%3E%3Crect width='7' height='9' x='14' y='12' rx='1'/%3E%3Crect width='7' height='5' x='3' y='16' rx='1'/%3E%3C/svg%3E"); mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect width='7' height='9' x='3' y='3' rx='1'/%3E%3Crect width='7' height='5' x='14' y='3' rx='1'/%3E%3Crect width='7' height='9' x='14' y='12' rx='1'/%3E%3Crect width='7' height='5' x='3' y='16' rx='1'/%3E%3C/svg%3E"); }
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(2)::before {
  -webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3 12h4l2-7 4 14 2-7h6'/%3E%3C/svg%3E"); mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3 12h4l2-7 4 14 2-7h6'/%3E%3C/svg%3E"); }
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(3)::before {
  -webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M10.3 2.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 2.9a2 2 0 0 0-3.4 0Z'/%3E%3Cpath d='M12 9v4M12 17h.01'/%3E%3C/svg%3E"); mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M10.3 2.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 2.9a2 2 0 0 0-3.4 0Z'/%3E%3Cpath d='M12 9v4M12 17h.01'/%3E%3C/svg%3E"); }
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(4)::before,
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(5)::before {
  -webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.3-4.3'/%3E%3C/svg%3E"); mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.3-4.3'/%3E%3C/svg%3E"); }
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(6)::before {
  -webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='16' y='16' width='6' height='6' rx='1'/%3E%3Crect x='2' y='16' width='6' height='6' rx='1'/%3E%3Crect x='9' y='2' width='6' height='6' rx='1'/%3E%3Cpath d='M5 16v-3h14v3M12 8v5'/%3E%3C/svg%3E"); mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='16' y='16' width='6' height='6' rx='1'/%3E%3Crect x='2' y='16' width='6' height='6' rx='1'/%3E%3Crect x='9' y='2' width='6' height='6' rx='1'/%3E%3Cpath d='M5 16v-3h14v3M12 8v5'/%3E%3C/svg%3E"); }
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(7)::before {
  -webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M12 7v5l3 2'/%3E%3C/svg%3E"); mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M12 7v5l3 2'/%3E%3C/svg%3E"); }
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(8)::before {
  -webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z'/%3E%3Cpath d='M14 2v6h6M8 13h8M8 17h6'/%3E%3C/svg%3E"); mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z'/%3E%3Cpath d='M14 2v6h6M8 13h8M8 17h6'/%3E%3C/svg%3E"); }
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(9)::before {
  -webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3Cpath d='M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1-2.8 2.8-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6v.2h-4V21a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1L4.2 17l.1-.1a1.7 1.7 0 0 0 .3-1.9A1.7 1.7 0 0 0 3 14H3v-4h.1a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9L4.2 7 7 4.2l.1.1A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-1.6v-.2h4V3a1.7 1.7 0 0 0 1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1L19.8 7l-.1.1a1.7 1.7 0 0 0-.3 1.9 1.7 1.7 0 0 0 1.6 1h.2v4H21a1.7 1.7 0 0 0-1.6 1Z'/%3E%3C/svg%3E"); mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3Cpath d='M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1-2.8 2.8-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6v.2h-4V21a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1L4.2 17l.1-.1a1.7 1.7 0 0 0 .3-1.9A1.7 1.7 0 0 0 3 14H3v-4h.1a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9L4.2 7 7 4.2l.1.1A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-1.6v-.2h4V3a1.7 1.7 0 0 0 1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1L19.8 7l-.1.1a1.7 1.7 0 0 0-.3 1.9 1.7 1.7 0 0 0 1.6 1h.2v4H21a1.7 1.7 0 0 0-1.6 1Z'/%3E%3C/svg%3E"); }
/* Compatibility for Streamlit builds that wrap each radio label in an option container. */
[data-testid="stSidebar"] [role="radiogroup"] { display:flex!important; flex-direction:column!important; gap:.42rem!important; width:100%!important; }
[data-testid="stSidebar"] [role="radiogroup"] > div { width:100%!important; margin:0!important; }
[data-testid="stSidebar"] [role="radiogroup"] label[data-testid="stRadioOption"] {
  position:relative!important; min-height:46px!important; width:100%!important; box-sizing:border-box!important;
  display:flex!important; align-items:center!important; gap:.78rem!important; padding:.72rem .82rem!important;
  border:1px solid #29243d!important; border-radius:13px!important;
  background:linear-gradient(145deg,#171326,#100e1b)!important;
  box-shadow:0 7px 18px rgba(0,0,0,.16)!important; color:#aaa5b9!important;
  transition:transform .18s ease,border-color .18s ease,background .18s ease,box-shadow .18s ease!important;
  cursor:pointer!important;
}
[data-testid="stSidebar"] [role="radiogroup"] label[data-testid="stRadioOption"]:hover {
  transform:translateX(3px)!important; border-color:#625187!important;
  background:linear-gradient(145deg,#21183a,#151124)!important;
  box-shadow:0 9px 22px rgba(83,57,129,.18)!important; color:#f1edff!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div[data-selected="true"] label,
[data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"] {
  border-color:#b39af7!important; background:linear-gradient(100deg,#6845b8 0%,#40286f 58%,#291d49 100%)!important;
  color:#fff!important; box-shadow:0 10px 26px rgba(91,63,153,.32),inset 0 1px rgba(255,255,255,.08)!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div[data-selected="true"] label::after,
[data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"]::after {
  content:""!important; position:absolute!important; left:-1px!important; top:9px!important; bottom:9px!important;
  width:3px!important; border-radius:999px!important; background:#dfd5ff!important; box-shadow:0 0 10px #c4b5fd!important;
}
[data-testid="stSidebar"] [role="radiogroup"] label[data-testid="stRadioOption"] > span { display:none!important; }
[data-testid="stSidebar"] [role="radiogroup"] label[data-testid="stRadioOption"] > div { flex:1!important; display:flex!important; align-items:center!important; min-width:0!important; }
[data-testid="stSidebar"] [role="radiogroup"] label[data-testid="stRadioOption"] > div > div { display:flex!important; align-items:center!important; }
[data-testid="stSidebar"] [role="radiogroup"] label[data-testid="stRadioOption"] > div > div > div:first-child { display:none!important; }
[data-testid="stSidebar"] [role="radiogroup"] label[data-testid="stRadioOption"] [data-testid="stMarkdownContainer"] { display:block!important; }
[data-testid="stSidebar"] [role="radiogroup"] label[data-testid="stRadioOption"] p {
  margin:0!important; font-size:.86rem!important; font-weight:600!important; letter-spacing:.005em!important; white-space:nowrap!important;
}
[data-testid="stSidebar"] [role="radiogroup"] label[data-testid="stRadioOption"]::before {
  content:""!important; flex:0 0 18px!important; width:18px!important; height:18px!important;
  background:#c4b5fd!important; opacity:.92!important;
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.3-4.3'/%3E%3C/svg%3E") center/contain no-repeat!important;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.3-4.3'/%3E%3C/svg%3E") center/contain no-repeat!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type(1) label::before {
  -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Crect width='7' height='9' x='3' y='3' rx='1'/%3E%3Crect width='7' height='5' x='14' y='3' rx='1'/%3E%3Crect width='7' height='9' x='14' y='12' rx='1'/%3E%3Crect width='7' height='5' x='3' y='16' rx='1'/%3E%3C/svg%3E") center/contain no-repeat!important;
  mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Crect width='7' height='9' x='3' y='3' rx='1'/%3E%3Crect width='7' height='5' x='14' y='3' rx='1'/%3E%3Crect width='7' height='9' x='14' y='12' rx='1'/%3E%3Crect width='7' height='5' x='3' y='16' rx='1'/%3E%3C/svg%3E") center/contain no-repeat!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type(2) label::before {
  -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Cpath d='M3 12h4l2-7 4 14 2-7h6'/%3E%3C/svg%3E") center/contain no-repeat!important;
  mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Cpath d='M3 12h4l2-7 4 14 2-7h6'/%3E%3C/svg%3E") center/contain no-repeat!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type(3) label::before {
  -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Cpath d='M10.3 2.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 2.9a2 2 0 0 0-3.4 0Z'/%3E%3Cpath d='M12 9v4M12 17h.01'/%3E%3C/svg%3E") center/contain no-repeat!important;
  mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Cpath d='M10.3 2.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 2.9a2 2 0 0 0-3.4 0Z'/%3E%3Cpath d='M12 9v4M12 17h.01'/%3E%3C/svg%3E") center/contain no-repeat!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type(4) label::before,
[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type(5) label::before {
  -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.3-4.3'/%3E%3C/svg%3E") center/contain no-repeat!important;
  mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.3-4.3'/%3E%3C/svg%3E") center/contain no-repeat!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type(6) label::before {
  -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Crect x='16' y='16' width='6' height='6' rx='1'/%3E%3Crect x='2' y='16' width='6' height='6' rx='1'/%3E%3Crect x='9' y='2' width='6' height='6' rx='1'/%3E%3Cpath d='M5 16v-3h14v3M12 8v5'/%3E%3C/svg%3E") center/contain no-repeat!important;
  mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Crect x='16' y='16' width='6' height='6' rx='1'/%3E%3Crect x='2' y='16' width='6' height='6' rx='1'/%3E%3Crect x='9' y='2' width='6' height='6' rx='1'/%3E%3Cpath d='M5 16v-3h14v3M12 8v5'/%3E%3C/svg%3E") center/contain no-repeat!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type(7) label::before {
  -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M12 7v5l3 2'/%3E%3C/svg%3E") center/contain no-repeat!important;
  mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M12 7v5l3 2'/%3E%3C/svg%3E") center/contain no-repeat!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type(8) label::before {
  -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Cpath d='M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z'/%3E%3Cpath d='M14 2v6h6M8 13h8M8 17h6'/%3E%3C/svg%3E") center/contain no-repeat!important;
  mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Cpath d='M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z'/%3E%3Cpath d='M14 2v6h6M8 13h8M8 17h6'/%3E%3C/svg%3E") center/contain no-repeat!important;
}
[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type(9) label::before {
  -webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3Cpath d='M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1-2.8 2.8-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6v.2h-4V21a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1L4.2 17l.1-.1a1.7 1.7 0 0 0 .3-1.9A1.7 1.7 0 0 0 3 14H3v-4h.1a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9L4.2 7 7 4.2l.1.1A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-1.6v-.2h4V3a1.7 1.7 0 0 0 1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1L19.8 7l-.1.1a1.7 1.7 0 0 0-.3 1.9 1.7 1.7 0 0 0 1.6 1h.2v4H21a1.7 1.7 0 0 0-1.6 1Z'/%3E%3C/svg%3E") center/contain no-repeat!important;
  mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.8'%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3Cpath d='M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1-2.8 2.8-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6v.2h-4V21a1.7 1.7 0 0 0-1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1L4.2 17l.1-.1a1.7 1.7 0 0 0 .3-1.9A1.7 1.7 0 0 0 3 14H3v-4h.1a1.7 1.7 0 0 0 1.6-1 1.7 1.7 0 0 0-.3-1.9L4.2 7 7 4.2l.1.1A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-1.6v-.2h4V3a1.7 1.7 0 0 0 1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1L19.8 7l-.1.1a1.7 1.7 0 0 0-.3 1.9 1.7 1.7 0 0 0 1.6 1h.2v4H21a1.7 1.7 0 0 0-1.6 1Z'/%3E%3C/svg%3E") center/contain no-repeat!important;
}
.block-container { max-width:1450px; padding-top:1.6rem; padding-left:2.2rem; padding-right:2.2rem; }
h1,h2,h3 { color:#f6f3ff !important; letter-spacing:-.02em; }
.demo-pill {display:inline-block;padding:5px 10px;border:1px solid #9B87F5;border-radius:999px;
background:#241942;color:#D8CCFF;font-size:12px;font-weight:600;letter-spacing:.08em}
.subtle { color:#aaa4bd; } .panel-title {color:#c4b5fd;font-weight:600}
.status-pill {padding:3px 8px;border-radius:999px;font-size:12px;font-weight:600}
[data-testid="stMetric"] {background:linear-gradient(145deg,#17132a,#100e1d);border:1px solid #30284b;
border-radius:12px;padding:14px;box-shadow:0 10px 30px rgba(0,0,0,.18)}
[data-testid="stMetricLabel"] {color:#aaa4bd} [data-testid="stMetricValue"] {color:#fff}
.metric-grid {display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr))!important;gap:.75rem;margin:.35rem 0 1.25rem}
.metric-card {min-height:108px;padding:16px 18px;border:1px solid #30284b;border-radius:12px;
background:linear-gradient(145deg,rgba(23,19,42,.96),rgba(16,14,29,.96));box-shadow:0 12px 30px rgba(0,0,0,.16)}
.metric-card .metric-label {color:#aaa4bd;font-size:.78rem;font-weight:600;text-transform:uppercase;letter-spacing:.055em}
.metric-card .metric-value {color:#fff;font-size:2rem;line-height:1.05;font-weight:600;margin:.55rem 0 .35rem}
.metric-card .metric-detail {color:#8f88a8;font-size:.76rem}
.metric-card.accent {border-top:2px solid #9B87F5}
.page-kicker {color:#aaa4bd;font-size:.86rem;margin-top:-.55rem}
@media (max-width:900px){.metric-grid{grid-template-columns:repeat(2,minmax(0,1fr))!important}.block-container{padding-left:1.2rem;padding-right:1.2rem}}
.streamlit-expanderHeader {background:#151225;color:#fff} .stTabs [aria-selected="true"] {color:#C4B5FD}
.stDataFrame {border:1px solid #30284b;border-radius:10px}
div[data-testid="stVerticalBlock"] > div:has(.panel-title) {border-radius:12px}
</style>
""", unsafe_allow_html=True)

SERVICE_DATA = services()
ANOMALY_DATA = anomalies()
SERIES_DATA = time_series()
INVESTIGATION_DATA = investigations()
INCIDENT_DATA = incidents()
DEPENDENCY_DATA = dependencies()


def load_api(path: str):
    try:
        return api.get(path), None
    except APIConnectionError as exc:
        return None, str(exc)


def load_demo_catalog():
    try:
        catalog, error = load_api("/api/demo/catalog")
        if error:
            return None
        return catalog
    except Exception:
        return None

try:
    AUTH_STATUS = api.get("/auth/status")
except APIConnectionError:
    AUTH_STATUS = {"enabled": False}

if AUTH_STATUS.get("enabled") and st.session_state.get("api_credentials"):
    api.set_basic_auth(*st.session_state["api_credentials"])

if AUTH_STATUS.get("enabled") and "api_credentials" not in st.session_state:
    st.sidebar.markdown("### Sign in")
    with st.sidebar.form("api_login"):
        login_user = st.text_input("Username")
        login_password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            api.set_basic_auth(login_user, login_password)
            try:
                api.post("/auth/login")
                st.session_state["api_credentials"] = (login_user, login_password)
            except APIConnectionError as exc:
                st.sidebar.error(str(exc))
    st.stop()

with st.spinner("Connecting to MicroSleuth API..."):
    API_SUMMARY, API_SUMMARY_ERROR = load_api("/api/dashboard/summary")
    API_ANOMALIES, API_ANOMALIES_ERROR = load_api("/api/anomalies")
    API_DEPENDENCIES, API_DEPENDENCIES_ERROR = load_api("/api/services")
    DEMO_CATALOG = load_demo_catalog()

if DEMO_CATALOG:
    SERVICE_DATA = DEMO_CATALOG["services"]
    ANOMALY_DATA = DEMO_CATALOG["anomalies"]
    SERIES_DATA = [{**row, "timestamp": pd.Timestamp(row["timestamp"])} for row in DEMO_CATALOG["time_series"]]
    INVESTIGATION_DATA = DEMO_CATALOG["investigations"]
    INCIDENT_DATA = [
        (row["incident_id"], row["timestamp"], row["root_cause"], row["severity"],
         row["affected_services"], row["confidence"], row["resolution"])
        for row in DEMO_CATALOG["incidents"]
    ]
    DEPENDENCY_DATA = [(row["source"], row["target"]) for row in DEMO_CATALOG["dependencies"]]

if API_ANOMALIES_ERROR:
    st.sidebar.warning("API unavailable · using clearly labeled DEMO DATA")
elif API_ANOMALIES:
    ANOMALY_DATA = API_ANOMALIES

if API_DEPENDENCIES and not API_DEPENDENCIES_ERROR:
    DEPENDENCY_DATA = API_DEPENDENCIES.get("dependencies", DEPENDENCY_DATA)

PAGES = [
    "Overview", "Live Monitoring", "Anomaly Detection", "Investigation Center",
    "Root Cause Analysis", "Service Dependency Map", "Incident History", "Reports",
    "Remediation Center", "Approval Package", "Risk Assessment", "Validation Plan",
    "Rollback Plan", "Human Approval Gate", "Incident Lifecycle", "Settings",
]

DEMO_REMEDIATION = {
    "investigation_id": "demo-db-pool",
    "event_id": "database-payment-service-latency_ms",
    "service": "payment-service",
    "root_cause": "Database connectivity problem",
    "status": "PENDING_HUMAN_APPROVAL",
    "decision_status": "PENDING_HUMAN_APPROVAL",
    "execution_status": "NOT_EXECUTED",
    "recommendation_only": True,
    "approval_required": True,
    "recommended_action": "Apply a controlled database connection pool increase for payment-service after confirming database capacity and active transaction health.",
    "reason": "Database connection pool exhaustion evidence supports the diagnosis. A bounded pool increase can restore acquisition capacity without changing database data.",
    "alternative_options": ["Terminate or optimize identified long-running transactions.", "Restart payment-service to clear stale connections.", "Route payment traffic to a standby capacity pool."],
    "risk_assessment": ["A larger pool can overload the database.", "Restarting or terminating transactions can interrupt in-flight work.", "A pool change can mask a transaction leak."],
    "expected_system_impact": "Payment latency and error rate should recover as acquisition wait time falls. Database active connection count may rise.",
    "affected_services": ["payment-service", "database"],
    "affected_dependencies": ["database connection pool", "database capacity", "payment-service connection configuration"],
    "severity": "CRITICAL",
    "priority": "P0",
    "pre_remediation_checks": ["Confirm database CPU, memory, I/O, active sessions, and max_connections.", "Confirm pool utilization and acquisition wait time.", "Identify long-running transactions.", "Confirm approved pool target and rollback target."],
    "validation_steps": ["Observe acquisition wait time for 15 minutes.", "Compare payment latency and error rate with baseline.", "Verify active connections remain below the safety ceiling.", "Check payment success and timeout rates."],
    "expected_validation_results": ["Acquisition wait time decreases.", "Payment p95 latency returns toward baseline.", "Payment error rate decreases.", "Database saturation does not increase."],
    "rollback_considerations": "Rollback if database saturation, elevated CPU/I/O, payment errors, or acquisition failures increase.",
    "rollback_procedure": ["Stop validation.", "Restore previous approved pool target.", "Verify reconnect and acquisition stability.", "Monitor payment and database health.", "Escalate if rollback fails."],
    "estimated_recovery_impact": "Estimated 10-30 minutes to observe improvement, with 15-30 minutes of validation.",
    "supporting_evidence": [{"kind": "supporting", "source": "logs", "detail": "Database connection pool exhausted", "timestamp": "2026-12-23T12:00:00Z"}],
    "confidence": 82.0,
    "human_decision": None,
    "reviewer": None,
    "comments": None,
    "stop_message": "STOPPED AT HUMAN APPROVAL GATE. This package is a recommendation only. No remediation has been executed.",
}

with st.sidebar:
    st.markdown("## ◈ MicroSleuth")
    st.caption("AI operations intelligence")
    st.markdown('<span class="demo-pill">● DEMO MODE</span>', unsafe_allow_html=True)
    page = st.radio("Workspace", PAGES, label_visibility="collapsed", key="page")
    st.divider()
    st.caption("Environment")
    st.selectbox("Data source", [f"{DATA_LABEL} — Simulated telemetry"], label_visibility="collapsed")
    st.caption("This dashboard uses simulated demo data only. It is separate from real monitoring integrations.")


def chart(fig, height=330):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Sans", color="#DCD7EA"), height=height,
        margin=dict(l=35, r=20, t=48, b=35),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    fig.update_xaxes(gridcolor="#29243b", zeroline=False)
    fig.update_yaxes(gridcolor="#29243b", zeroline=False)
    st.plotly_chart(fig, use_container_width=True)


def line_chart(field, title, color=VIOLET, fill=False):
    df = pd.DataFrame(SERIES_DATA)
    fig = go.Figure(go.Scatter(
        x=df["timestamp"], y=df[field], mode="lines", name=title,
        line=dict(color=color, width=3),
        fill="tozeroy" if fill else None,
        fillcolor="rgba(155,135,245,.12)",
    ))
    fig.update_layout(title=title)
    chart(fig)


def severity_badge(severity):
    colors = {"CRITICAL": RED, "HIGH": "#F97316", "MEDIUM": AMBER, "LOW": GREEN}
    return f'<span class="status-pill" style="color:{colors.get(severity, VIOLET)};background:{colors.get(severity, VIOLET)}22">{html.escape(severity)}</span>'


st.markdown('<div style="display:flex;justify-content:flex-end"><span class="demo-pill">DEMO DATA · NOT PRODUCTION TELEMETRY</span></div>', unsafe_allow_html=True)
st.title(page)


if page == "Overview":
    unhealthy = [s for s in SERVICE_DATA if s["health"] != "Healthy"]
    st.markdown('<div class="page-kicker">Executive operations view · 2026-12-23 · DEMO DATA</div>', unsafe_allow_html=True)
    metrics = [
        ("Monitored services", len(SERVICE_DATA), "8 service catalog"),
        ("Healthy services", sum(s["health"] == "Healthy" for s in SERVICE_DATA), "operational"),
        ("Unhealthy services", len(unhealthy), "degraded or critical"),
        ("Active anomalies", len(ANOMALY_DATA), "current demo window"),
        ("Critical incidents", sum(a["severity"] == "CRITICAL" for a in ANOMALY_DATA), "require attention"),
        ("Active investigations", sum(i["status"] == "Inconclusive" for i in INVESTIGATION_DATA), "awaiting evidence"),
        ("Resolved incidents", sum(r[-1] == "Resolved" for r in INCIDENT_DATA), "historical"),
        ("Average confidence", f"{sum(i['confidence'] for i in INVESTIGATION_DATA)/len(INVESTIGATION_DATA):.1f}%", "demo investigations"),
    ]
    cards = "".join(
        f'<div class="metric-card accent"><div class="metric-label">{html.escape(label)}</div>'
        f'<div class="metric-value">{html.escape(str(value))}</div>'
        f'<div class="metric-detail">{html.escape(delta)}</div></div>'
        for label, value, delta in metrics
    )
    st.markdown(f'<div class="metric-grid">{cards}</div>', unsafe_allow_html=True)

    left, right = st.columns([1.7, 1])
    with left:
        line_chart("errors", "Error rate (%)", RED, True)
    with right:
        df = pd.DataFrame(SERVICE_DATA)
        fig = go.Figure(go.Bar(
            x=df["name"], y=df["requests"], marker=dict(
                color=[RED if s["health"] == "Critical" else AMBER if s["health"] == "Degraded" else VIOLET for s in SERVICE_DATA]
            ),
        ))
        fig.update_layout(title="Request volume (demo req/min)", xaxis_tickangle=-35)
        chart(fig)

    st.subheader("Service health")
    health_df = pd.DataFrame(SERVICE_DATA)[["name", "health", "cpu", "memory", "requests", "latency", "errors", "uptime"]]
    st.dataframe(health_df, use_container_width=True, hide_index=True)


elif page == "Live Monitoring":
    st.caption("Interactive replay · 48 five-minute demo samples")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("CPU", f"{SERIES_DATA[-1]['cpu']}%", "-2.4% vs prior")
    c2.metric("Memory", f"{SERIES_DATA[-1]['memory']}%", "+1.8% vs prior")
    c3.metric("P95 response", f"{SERIES_DATA[-1]['latency']} ms", "+145 ms")
    c4.metric("Request traffic", f"{SERIES_DATA[-1]['traffic']:,.0f}/min", "+12.3%")

    grid = st.columns(2)
    for i, (field, title, color) in enumerate([
        ("cpu", "CPU usage (%)", VIOLET), ("memory", "Memory usage (%)", LAVENDER),
        ("latency", "API response time (ms)", "#E879F9"), ("traffic", "Request traffic (req/min)", "#A78BFA"),
        ("errors", "Error rate (%)", RED), ("payment_success", "Payment success rate (%)", GREEN),
    ]):
        with grid[i % 2]:
            line_chart(field, title, color, True)

    st.subheader("Payment outcomes")
    df = pd.DataFrame(SERIES_DATA)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["payment_success"], name="Success", line=dict(color=GREEN, width=3)))
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["payment_failure"], name="Failure", line=dict(color=RED, width=3)))
    fig.update_layout(title="Payment success vs failure rate (%)")
    chart(fig)


elif page == "Anomaly Detection":
    search = st.text_input("Search anomalies", placeholder="Service, metric or description")
    severities = st.multiselect("Severity", ["CRITICAL", "HIGH", "MEDIUM", "LOW"], default=["CRITICAL", "HIGH", "MEDIUM", "LOW"])
    found = [a for a in ANOMALY_DATA if a["severity"] in severities and search.lower() in " ".join(str(v) for v in a.values()).lower()]
    st.caption(f"{len(found)} of {len(ANOMALY_DATA)} DEMO anomaly events")
    if found:
        rows = []
        for a in found:
            rows.append({
                "Event ID": a["event_id"], "Service": a["service"], "Metric": a["metric"],
                "Baseline": a["baseline"], "Current": a["current"], "Deviation %": a["deviation_pct"],
                "Severity": a["severity"], "Timestamp": a["timestamp"], "Description": a["description"],
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        fig = go.Figure(go.Bar(
            x=[a["deviation_pct"] for a in found], y=[a["event_id"] for a in found],
            orientation="h", marker=dict(color=[RED if a["severity"] == "CRITICAL" else AMBER if a["severity"] == "HIGH" else VIOLET for a in found]),
        ))
        fig.update_layout(title="Deviation by anomaly", xaxis_title="Deviation (%)")
        chart(fig)
    else:
        st.info("No anomalies match the current filters.")


elif page == "Investigation Center":
    if st.button("Run demo investigation", type="primary"):
        try:
            result = api.post("/api/pipeline/run", json={})
            st.session_state["demo_full_result"] = result
            st.session_state["demo_investigation_ran"] = True
        except APIConnectionError as exc:
            st.warning(f"Full demo requires the API: {exc}")
    if st.session_state.get("demo_full_result"):
        result = st.session_state["demo_full_result"]
        st.success("Full Level 1 + Level 2 demo completed. The workflow stopped at the human approval gate.")
        st.write(f"Diagnosis: **{result['investigation']['status']}** · Root cause: **{result['investigation'].get('root_cause')}**")
        if result.get("remediation"):
            st.write(f"Remediation status: **{result['remediation']['status']}** · Execution: **{result['remediation']['execution_status']}**")
            st.info(result["remediation"]["stop_message"])
    inv = st.selectbox("Investigation", INVESTIGATION_DATA, format_func=lambda i: f"{i['id']} · {i['title']}")
    st.markdown(f"### {inv['title']}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Status", inv["status"])
    c2.metric("Confidence", f"{inv['confidence']}%")
    c3.metric("Affected service", inv["service"])

    st.markdown("#### Investigation stages")
    stage_cols = st.columns(len(inv["stages"]))
    for i, stage in enumerate(inv["stages"]):
        stage_cols[i].markdown(f"<div style='text-align:center;padding:8px;border:1px solid #3d335c;border-radius:8px'><b>{i+1}</b><br>{html.escape(stage)}</div>", unsafe_allow_html=True)

    left, right = st.columns([1.1, 1])
    with left:
        st.markdown("#### Hypotheses")
        for name, verdict, support, contradict in inv["hypotheses"]:
            with st.expander(f"{name} · {verdict}", expanded=(verdict in ("Selected", "Plausible"))):
                st.markdown(f"**Supporting evidence**  \n{support}")
                st.markdown(f"**Contradicting evidence**  \n{contradict}")
    with right:
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=inv["confidence"], number={"suffix": "%"},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": VIOLET},
                   "steps": [{"range": [0, 50], "color": "#2a243b"}, {"range": [50, 75], "color": "#3b3159"}, {"range": [75, 100], "color": "#4c3c76"}]},
        ))
        fig.update_layout(title="Evidence-based confidence", height=290)
        chart(fig, 290)

    st.markdown("#### Final diagnosis")
    st.info(inv["diagnosis"])
    st.markdown("#### Rejected or inconclusive hypotheses")
    st.write(" · ".join(h[0] for h in inv["hypotheses"] if h[1] not in ("Selected", "Plausible")))
    st.markdown("#### Diagnostic recommendations")
    for rec in inv["recommendations"]:
        st.write(f"- {rec}")


elif page == "Root Cause Analysis":
    report = st.selectbox("Report", INVESTIGATION_DATA, format_func=lambda i: f"{i['id']} · {i['title']}")
    st.markdown(f"## {report.get('title') or report.get('root_cause') or report.get('status', 'Investigation report')}")
    st.caption(f"{DATA_LABEL} investigation report · {report['id']}")
    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown("### Executive diagnosis")
        st.write(report.get("diagnosis") or report.get("explanation", "No explanation available"))
        st.markdown("### Evidence explanation")
        for hypothesis in report["hypotheses"]:
            if isinstance(hypothesis, dict):
                name = hypothesis.get("name", "Hypothesis")
                verdict = hypothesis.get("verdict", "unknown")
                support_items = hypothesis.get("supporting", [])
                contradict_items = hypothesis.get("contradicting", [])
                support = "; ".join(e.get("detail", str(e)) if isinstance(e, dict) else str(e) for e in support_items) or "None recorded"
                contradict = "; ".join(e.get("detail", str(e)) if isinstance(e, dict) else str(e) for e in contradict_items) or "None recorded"
            else:
                name, verdict, support, contradict = hypothesis
            st.markdown(f"**{name} — {verdict}**")
            st.write(f"Supporting: {support}")
            st.write(f"Contradicting: {contradict}")
    with c2:
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=report["confidence"], number={"suffix": "%"},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": VIOLET}},
        ))
        fig.update_layout(height=280)
        chart(fig, 280)
        st.metric("Report status", report["status"])
    st.markdown("### Diagnostic recommendations")
    for i, rec in enumerate(report.get("recommendations") or report.get("next_steps", []), 1):
        st.write(f"{i}. {rec}")


elif page == "Service Dependency Map":
    st.caption("Arrows indicate a downstream dependency. Red nodes are incident-related; amber nodes are degraded.")
    g = nx.DiGraph(DEPENDENCY_DATA)
    for s in SERVICE_DATA:
        if s["name"] not in g:
            g.add_node(s["name"])
    pos = nx.spring_layout(g, seed=23, k=0.72)
    fig = go.Figure()
    for a, b in g.edges:
        fig.add_trace(go.Scatter(
            x=[pos[a][0], pos[b][0], None], y=[pos[a][1], pos[b][1], None],
            mode="lines", line=dict(color="#57506e", width=1.5), hoverinfo="skip", showlegend=False,
        ))
    health = {s["name"]: s["health"] for s in SERVICE_DATA}
    names = list(g.nodes)
    fig.add_trace(go.Scatter(
        x=[pos[n][0] for n in names], y=[pos[n][1] for n in names],
        mode="markers+text", text=names, textposition="bottom center",
        marker=dict(size=30, color=[RED if health.get(n) == "Critical" else AMBER if health.get(n) == "Degraded" else VIOLET for n in names],
                    line=dict(color="#E9E3FF", width=1)),
        textfont=dict(color="#F4F1FF", size=10), showlegend=False,
    ))
    fig.update_layout(showlegend=False, height=560)
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    chart(fig, 560)
    c1, c2 = st.columns(2)
    c1.dataframe(pd.DataFrame(DEPENDENCY_DATA, columns=["Source", "Depends on"]), use_container_width=True, hide_index=True)
    c2.markdown("#### Incident-related nodes")
    for s in SERVICE_DATA:
        if s["incident"]:
            st.write(f"- **{s['name']}** · {s['health']} · {s['errors']}% demo errors")


elif page == "Incident History":
    severity = st.multiselect("Filter severity", ["Critical", "High", "Medium", "Low"], default=["Critical", "High", "Medium", "Low"])
    status = st.multiselect("Filter status", ["Resolved", "Monitoring"], default=["Resolved", "Monitoring"])
    rows = []
    for event_id, timestamp, root_cause, sev, affected, confidence, resolution in INCIDENT_DATA:
        if sev in severity and resolution in status:
            rows.append({"Incident ID": event_id, "Timestamp": timestamp, "Root cause": root_cause,
                         "Severity": sev, "Affected services": affected, "Confidence": confidence,
                         "Resolution": resolution})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    if rows:
        df = pd.DataFrame(rows)
        fig = go.Figure(go.Scatter(
            x=df["Timestamp"], y=df["Confidence"], mode="markers",
            marker=dict(size=13, color=[RED if s == "Critical" else AMBER if s == "High" else VIOLET for s in df["Severity"]]),
            text=df["Incident ID"], hovertemplate="%{text}<br>Confidence %{y}%<extra></extra>",
        ))
        fig.update_layout(title="Historical confidence scores", yaxis_range=[40, 100])
        chart(fig)


elif page == "Reports":
    api_reports, api_reports_error = load_api("/api/reports")
    report_options = api_reports if api_reports and not api_reports_error else INVESTIGATION_DATA
    report = st.selectbox("Report", report_options, format_func=lambda i: f"{i['id']} · {i.get('title', i.get('scenario', 'investigation'))}")
    st.markdown(f"## {report.get('title') or report.get('root_cause') or report.get('status', 'Investigation report')}")
    st.caption(f"{DATA_LABEL} investigation report · {report['id']}")
    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown("### Executive diagnosis")
        st.write(report.get("diagnosis") or report.get("explanation", "No explanation available"))
        st.markdown("### Evidence explanation")
        for hypothesis in report["hypotheses"]:
            if isinstance(hypothesis, dict):
                name = hypothesis.get("name", "Hypothesis")
                verdict = hypothesis.get("verdict", "unknown")
                support_items = hypothesis.get("supporting", [])
                contradict_items = hypothesis.get("contradicting", [])
                support = "; ".join(e.get("detail", str(e)) if isinstance(e, dict) else str(e) for e in support_items) or "None recorded"
                contradict = "; ".join(e.get("detail", str(e)) if isinstance(e, dict) else str(e) for e in contradict_items) or "None recorded"
            else:
                name, verdict, support, contradict = hypothesis
            st.markdown(f"**{name} — {verdict}**")
            st.write(f"Supporting: {support}")
            st.write(f"Contradicting: {contradict}")
    with c2:
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=report["confidence"], number={"suffix": "%"},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": VIOLET}},
        ))
        fig.update_layout(height=280)
        chart(fig, 280)
        st.metric("Report status", report["status"])
    st.markdown("### Diagnostic recommendations")
    for i, rec in enumerate(report.get("recommendations") or report.get("next_steps", []), 1):
        st.write(f"{i}. {rec}")
    st.download_button(
        "Download DEMO report (JSON)" if not api_reports else "Download API report (JSON)",
        __import__("json").dumps(report, indent=2), f"{report['id']}-demo.json", "application/json",
    )
    if api_reports and not api_reports_error:
        try:
            pdf = api.get_bytes(f"/api/reports/{report['id']}/pdf")
            st.download_button("Download API report (PDF)", pdf, f"{report['id']}.pdf", "application/pdf")
        except APIConnectionError as exc:
            st.warning(str(exc))


elif page == "Remediation Center":
    st.caption("Recommendation-only remediation packages generated after evidence-backed diagnosis.")
    try:
        packages = api.get("/api/remediations")
    except APIConnectionError:
        packages = [DEMO_REMEDIATION]
    package = st.selectbox("Remediation package", packages, format_func=lambda p: f"{p['investigation_id']} · {p['root_cause']}")
    st.markdown(f"### {package['recommended_action']}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Status", package["status"])
    c2.metric("Priority", package["priority"])
    c3.metric("Execution", package["execution_status"])
    st.markdown("#### Why this remediation")
    st.write(package["reason"])
    st.markdown("#### Alternative options")
    for option in package["alternative_options"]:
        st.write(f"- {option}")
    st.markdown("#### Affected services and dependencies")
    st.write("Services: " + ", ".join(package["affected_services"]))
    st.write("Dependencies: " + ", ".join(package["affected_dependencies"]))
    st.warning("Recommendation only. No remediation execution path exists.")


elif page == "Approval Package":
    try:
        packages = api.get("/api/remediations")
    except APIConnectionError:
        packages = [DEMO_REMEDIATION]
    package = st.selectbox("Approval package", packages, format_func=lambda p: f"{p['investigation_id']} · {p['status']}")
    st.markdown(f"## Approval Package · {package['investigation_id']}")
    st.warning("This package is a recommendation only. It does not authorize or execute remediation.")
    st.markdown("### Diagnosis and recommendation")
    st.write(f"**Root cause:** {package['root_cause']}")
    st.write(f"**Recommended action:** {package['recommended_action']}")
    st.write(f"**Reason:** {package['reason']}")
    st.markdown("### Risk, impact and scope")
    st.write("**Risks:** " + "; ".join(package["risk_assessment"]))
    st.write("**Expected impact:** " + package["expected_system_impact"])
    st.write("**Affected services:** " + ", ".join(package["affected_services"]))
    st.write("**Affected dependencies:** " + ", ".join(package["affected_dependencies"]))
    st.markdown("### Validation and rollback")
    st.write("**Prechecks:** " + "; ".join(package["pre_remediation_checks"]))
    st.write("**Validation:** " + "; ".join(package["validation_steps"]))
    st.write("**Expected results:** " + "; ".join(package["expected_validation_results"]))
    st.write("**Rollback:** " + "; ".join(package["rollback_procedure"]))
    st.markdown("### Evidence and confidence")
    st.metric("Evidence confidence", f"{package['confidence']}%")
    for evidence in package["supporting_evidence"]:
        st.write(f"- {evidence['kind']} · {evidence['source']} · {evidence['detail']}")
    st.info(package["stop_message"])


elif page == "Risk Assessment":
    st.markdown("### Remediation risk assessment")
    st.write(DEMO_REMEDIATION["risk_assessment"])
    st.markdown("### Expected system impact")
    st.write(DEMO_REMEDIATION["expected_system_impact"])
    st.markdown("### Severity and priority")
    st.metric("Severity", DEMO_REMEDIATION["severity"])
    st.metric("Priority", DEMO_REMEDIATION["priority"])
    st.markdown("### Affected services and dependencies")
    st.write(", ".join(DEMO_REMEDIATION["affected_services"]))
    st.write(", ".join(DEMO_REMEDIATION["affected_dependencies"]))
    st.warning("Risk assessment is recommendation-only and requires owner review.")


elif page == "Validation Plan":
    st.markdown("### Pre-remediation checks")
    for item in DEMO_REMEDIATION["pre_remediation_checks"]:
        st.write(f"- {item}")
    st.markdown("### Step-by-step validation")
    for i, item in enumerate(DEMO_REMEDIATION["validation_steps"], 1):
        st.write(f"{i}. {item}")
    st.markdown("### Expected validation results")
    for item in DEMO_REMEDIATION["expected_validation_results"]:
        st.write(f"- {item}")


elif page == "Rollback Plan":
    st.markdown("### Rollback considerations")
    st.write(DEMO_REMEDIATION["rollback_considerations"])
    st.markdown("### Rollback procedure")
    for i, item in enumerate(DEMO_REMEDIATION["rollback_procedure"], 1):
        st.write(f"{i}. {item}")
    st.markdown("### Estimated recovery impact")
    st.write(DEMO_REMEDIATION["estimated_recovery_impact"])
    st.error("Rollback procedures are documentation only. MicroSleuth AI does not execute rollback.")


elif page == "Human Approval Gate":
    st.markdown("## Mandatory Human Approval Gate")
    st.error("STOPPED · AWAITING HUMAN APPROVAL")
    st.write("The system generated a recommendation and complete approval package. It stopped before any remediation action.")
    try:
        packages = api.get("/api/remediations")
    except APIConnectionError:
        packages = [DEMO_REMEDIATION]
    package = st.selectbox("Package", packages, format_func=lambda p: f"{p['investigation_id']} · {p['status']}")
    reviewer = st.text_input("Reviewer name", key="approval_reviewer")
    comments = st.text_area("Decision comments", key="approval_comments")
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Review Approval Package"):
        st.session_state["page"] = "Approval Package"
        st.rerun()
    def record(decision):
        if not reviewer.strip():
            st.error("Reviewer name is required.")
            return
        try:
            api.post(f"/api/approval-packages/{package['investigation_id']}/decision",
                     json={"decision": decision, "reviewer": reviewer.strip(), "comments": comments})
            st.success(f"{decision} recorded in the application database. No remediation was executed.")
            st.rerun()
        except APIConnectionError as exc:
            st.warning(f"Decision requires the API: {exc}")
    if c2.button("Approve Recommendation"):
        record("APPROVED")
    if c3.button("Reject Recommendation"):
        record("REJECTED")
    if c4.button("Request Changes"):
        record("CHANGES_REQUESTED")
    st.info(f"Decision status: {package['decision_status']} · Execution status: {package['execution_status']}")
    st.warning("Approve does not execute remediation. It only records a human decision in SQLite.")


elif page == "Incident Lifecycle":
    st.markdown("## Incident Lifecycle")
    stages = ["OBSERVE", "DETECT", "INVESTIGATE", "VERIFY", "DIAGNOSE", "RECOMMEND",
              "RISK ASSESSMENT", "APPROVAL PACKAGE", "HUMAN APPROVAL GATE", "STOP"]
    for i, stage in enumerate(stages, 1):
        st.markdown(f"<div style='padding:10px;border:1px solid #3d335c;border-radius:8px;margin:6px 0'><b>{i}. {stage}</b></div>", unsafe_allow_html=True)
    st.error("The workflow stops at HUMAN APPROVAL GATE. Remediation is never executed.")


elif page == "Settings":
    st.caption("Demo environment configuration")
    st.toggle("Demo mode", value=True, disabled=True)
    st.text_input("Demo data source", value="Central monitoring.demo_data provider", disabled=True)
    st.slider("Anomaly confidence threshold", 0, 100, 60)
    st.slider("Demo refresh interval (seconds)", 2, 30, 5)
    st.info("DEMO DATA is simulated telemetry and is kept separate from production monitoring integrations.")
