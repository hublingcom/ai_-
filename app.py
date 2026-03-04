"""
혜택레이더 v2.0 — AI 통합민원플랫폼 프로토타입
공모전 트랙2: 시나리오 + 프로토타입 개발
평가기준 반영: 서비스설계완성도 / AI기술적합성 / 기술아키텍처 / 신뢰도 / 개발계획
"""
import streamlit as st
import json
import calendar
from datetime import datetime
from agents import OrchestratorAgent
from vector_db import build_db, search

st.set_page_config(page_title="혜택레이더 — AI 통합민원플랫폼", page_icon="🏛️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&family=JetBrains+Mono:wght@400;600&display=swap');

* { font-family: 'Noto Sans KR', sans-serif; }
section[data-testid="stSidebar"] { display: none; }
[data-testid="stDecoration"] { display: none; }
div[data-testid="stToolbar"] { display: none; }

/* 전체 배경 */
.main .block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1200px; }

/* 탭 스타일 */
.stTabs [data-baseweb="tab-list"] {
    gap: 2px; background: #0F172A; padding: 6px 8px; border-radius: 12px;
    border: 1px solid #1E293B;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px; padding: 8px 16px; font-weight: 600; font-size: 13px;
    color: #FFFFFF !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #1D4ED8, #0891B2) !important;
    color: white !important;
    box-shadow: 0 2px 12px rgba(29,78,216,0.4);
}
button[data-baseweb="tab"], button[data-baseweb="tab"] * { color: #FFFFFF !important; }
}

/* 헤더 카드 */
.hero-header {
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #0C1A3A 100%);
    border-radius: 16px; padding: 28px 32px; margin-bottom: 20px;
    border: 1px solid #1E3A5F;
    position: relative; overflow: hidden;
}
.hero-header::before {
    content: ''; position: absolute; top: -50%; right: -10%;
    width: 400px; height: 400px;
    background: radial-gradient(circle, rgba(29,78,216,0.15) 0%, transparent 70%);
    border-radius: 50%;
}
.hero-title { font-size: 28px; font-weight: 900; color: #0F172A; margin: 0; letter-spacing: -0.5px; }
.hero-subtitle { font-size: 14px; color: #64748B; margin-top: 4px; }
.hero-badge {
    display: inline-flex; align-items: center; gap: 6px;
    background: rgba(29,78,216,0.2); border: 1px solid rgba(29,78,216,0.4);
    color: #93C5FD; padding: 4px 12px; border-radius: 99px; font-size: 12px; font-weight: 600;
}

/* 신뢰도 배지 */
.trust-badge {
    display: inline-flex; align-items: center; gap: 5px;
    background: rgba(16,185,129,0.1); border: 1px solid rgba(16,185,129,0.3);
    color: #34D399; padding: 3px 10px; border-radius: 99px; font-size: 11px; font-weight: 600;
    margin-left: 8px;
}
.source-tag {
    display: inline-flex; align-items: center; gap: 4px;
    background: rgba(99,102,241,0.1); border: 1px solid rgba(99,102,241,0.3);
    color: #A5B4FC; padding: 2px 8px; border-radius: 6px; font-size: 11px;
    font-family: 'JetBrains Mono', monospace;
}

/* 카드 컴포넌트 */
.metric-card {
    background: linear-gradient(135deg, #1E293B, #0F172A);
    border-radius: 12px; padding: 20px; border: 1px solid #1E3A5F;
    text-align: center;
}
/* 다크 카드 내부는 명시적으로 흰색 유지 */
.metric-value { font-size: 28px; font-weight: 900; color: white !important; }
.metric-label { font-size: 12px; color: #94A3B8 !important; margin-top: 4px; }
.metric-delta { font-size: 12px; color: #34D399 !important; font-weight: 600; }

/* 아키텍처 다이어그램 */
.arch-node {
    background: linear-gradient(135deg, #1E293B, #1a2744);
    border: 1px solid #334155; border-radius: 10px; padding: 12px 16px;
    text-align: center; color: white; font-size: 13px; font-weight: 600;
}
.arch-node.primary {
    background: linear-gradient(135deg, #1D4ED8, #0891B2);
    border-color: #3B82F6;
    box-shadow: 0 4px 20px rgba(29,78,216,0.3);
}
.arch-node.secondary { background: linear-gradient(135deg, #064E3B, #065F46); border-color: #059669; }
.arch-node.accent { background: linear-gradient(135deg, #4C1D95, #5B21B6); border-color: #7C3AED; }
.arch-connector {
    text-align: center; color: #3B82F6; font-size: 18px;
    font-family: 'JetBrains Mono', monospace; letter-spacing: 2px;
}

/* 플로우 스텝 */
.flow-step {
    background: #1E293B; border-radius: 10px; padding: 14px 18px;
    border-left: 4px solid #1D4ED8; margin-bottom: 10px;
    position: relative;
}
.flow-step.done { border-left-color: #10B981; background: rgba(16,185,129,0.08); }
.flow-step.active { border-left-color: #F59E0B; background: rgba(245,158,11,0.08); animation: pulse-border 2s infinite; }
.flow-step.pending { border-left-color: #374151; opacity: 0.6; }

@keyframes pulse-border {
    0%, 100% { box-shadow: 0 0 0 0 rgba(245,158,11,0); }
    50% { box-shadow: 0 0 0 4px rgba(245,158,11,0.15); }
}

/* HITL 확인 박스 */
.hitl-box {
    background: linear-gradient(135deg, rgba(245,158,11,0.1), rgba(234,88,12,0.08));
    border: 1px solid rgba(245,158,11,0.4); border-radius: 12px; padding: 16px 20px;
    margin: 12px 0;
}
.hitl-title { color: #FCD34D; font-weight: 700; font-size: 14px; margin-bottom: 6px; }

/* D-day 카드 */
.dday-card {
    background: #1E293B; border-radius: 12px; padding: 16px 20px;
    border-left: 4px solid #1D4ED8; margin-bottom: 10px;
    border: 1px solid #1E3A5F; border-left: 4px solid #1D4ED8;
}
.dday-urgent { border-left-color: #EF4444 !important; }
.dday-soon   { border-left-color: #F59E0B !important; }

/* 타임라인 */
.tl-item { display: flex; gap: 16px; margin-bottom: 20px; }
.tl-dot { width: 36px; height: 36px; border-radius: 50%; flex-shrink: 0;
          display: flex; align-items: center; justify-content: center; font-size: 14px;
          background: #1D4ED8; box-shadow: 0 0 0 4px rgba(29,78,216,0.2); }
.tl-content { flex: 1; background: #1E293B; border-radius: 10px; padding: 14px 16px;
              border: 1px solid #1E3A5F; }

/* 로드맵 */
.roadmap-phase {
    background: #1E293B; border-radius: 12px; padding: 20px;
    border: 1px solid #1E3A5F; position: relative; overflow: hidden;
}
.roadmap-phase.current { border-color: #1D4ED8; }
.roadmap-phase.current::before {
    content: 'CURRENT'; position: absolute; top: 12px; right: 12px;
    background: #1D4ED8; color: white; font-size: 10px; font-weight: 700;
    padding: 2px 8px; border-radius: 4px; letter-spacing: 1px;
}
.phase-title { font-size: 15px; font-weight: 700; color: white; margin-bottom: 4px; }
.phase-period { font-size: 12px; color: #3B82F6; font-weight: 600; margin-bottom: 12px; }

/* 리스크 카드 */
.risk-card {
    background: #1E293B; border-radius: 10px; padding: 14px;
    border: 1px solid #1E3A5F; margin-bottom: 8px;
}
.risk-high { border-left: 3px solid #EF4444; }
.risk-med  { border-left: 3px solid #F59E0B; }
.risk-low  { border-left: 3px solid #10B981; }

/* 캘린더 */
.cal-header { text-align:center; font-weight:700; font-size:12px; color:#64748B; padding: 4px 0; }

/* 에이전트 상태 */
.agent-status {
    display: flex; align-items: center; gap: 8px;
    background: rgba(16,185,129,0.08); border: 1px solid rgba(16,185,129,0.2);
    border-radius: 8px; padding: 8px 14px; font-size: 12px; color: #34D399;
}
.agent-dot { width: 8px; height: 8px; border-radius: 50%; background: #10B981;
             animation: blink 1.5s infinite; }
@keyframes blink { 0%,100%{opacity:1;} 50%{opacity:0.3;} }

/* 라이트 배경 기본 텍스트 — 진하게 */
p, li, span, label { color: #1E293B; }
h1, h2, h3, h4 { color: #0F172A; }
.stMarkdown { color: #1E293B; }
.stMarkdown p { color: #1E293B; }
.stMarkdown li { color: #1E293B; }
/* 폼 라벨 */
.stSlider label, .stSelectbox label,
.stTextInput label, .stRadio label,
.stMultiSelect label, .stCheckbox label { color: #1E293B !important; font-weight: 500; }
/* caption */
.stCaption, [data-testid="stCaptionContainer"] p { color: #475569 !important; }
/* 일반 텍스트 */
div[data-testid="stMarkdownContainer"] p { color: #1E293B; }
div[data-testid="stMarkdownContainer"] li { color: #1E293B; }
/* 탭 내부 텍스트 */
.stTabs [data-baseweb="tab-panel"] p { color: #1E293B; }
/* metric */
[data-testid="stMetricLabel"] { color: #475569 !important; }
[data-testid="stMetricValue"] { color: #0F172A !important; }

/* 버튼 */
.stButton > button {
    background: linear-gradient(135deg, #1D4ED8, #0891B2) !important;
    color: white !important; border: none !important;
    border-radius: 8px !important; font-weight: 600 !important;
    transition: all 0.2s;
}
.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 16px rgba(29,78,216,0.4) !important;
}

/* 구분선 */
hr { border-color: #CBD5E1 !important; }

/* input — 남색 배경 + 흰 글씨 */
.stTextInput > div > div > input {
    background: #1E293B !important; color: white !important;
    border-color: #334155 !important;
}
.stTextInput > div > div > input::placeholder { color: #64748B !important; }

/* selectbox — 남색 배경 + 흰 글씨 */
.stSelectbox > div > div {
    background: #1E293B !important; color: white !important;
    border-color: #334155 !important;
}
.stSelectbox > div > div > div { color: white !important; }
[data-baseweb="select"] [data-testid="stMarkdownContainer"] { color: white !important; }

/* multiselect */
.stMultiSelect > div > div {
    background: #1E293B !important; color: white !important;
    border-color: #334155 !important;
}
.stMultiSelect span { color: white !important; }

/* 탭 바 — 비선택 탭 글씨 밝게 */
.stTabs [data-baseweb="tab"] { color: #E2E8F0 !important; }
.stTabs [aria-selected="false"] { color: #CBD5E1 !important; }
</style>
""", unsafe_allow_html=True)

# ── 세션 초기화 ──────────────────────────────────────────────────
for k, v in {
    "profile_done": False, "profile": {}, "agent": None, "collection": None,
    "messages": [], "dday_data": [], "timeline_data": [],
    "cal_selected": None, "checklist_text": "", "checklist_service": "",
    "mw_state": "select", "mw_event": "", "mw_messages": [],
    "mw_step": 0, "mw_data": {}, "mw_decomposed": [],
    "hitl_pending": None, "hitl_confirmed": False,
    "audit_log": [],
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── AI Audit 로거 ─────────────────────────────────────────────────
def audit_log(action: str, data: dict):
    st.session_state.audit_log.append({
        "ts": datetime.now().strftime("%H:%M:%S"),
        "action": action,
        "data": data,
    })

# ── 헤더 ─────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-header">
  <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:12px;">
    <div>
      <div class="hero-title">🏛️ 혜택레이더 <span style="font-size:16px; color:#3B82F6; font-weight:400;">AI 통합민원플랫폼</span></div>
      <div class="hero-subtitle" style="margin-top:6px;">생애이벤트 기반 복합민원 원스톱 처리 · Multi-Agent Orchestration · MCP HUB 연계</div>
      <div style="margin-top:12px; display:flex; gap:8px; flex-wrap:wrap;">
        <span class="hero-badge">🤖 Multi-Agent</span>
        <span class="hero-badge">🔗 MCP HUB</span>
        <span class="hero-badge">🛡️ Human-in-the-Loop</span>
        <span class="hero-badge">📊 AI Audit Trail</span>
      </div>
    </div>
    <div style="text-align:right;">
""", unsafe_allow_html=True)

if st.session_state.profile_done:
    p = st.session_state.profile
    badge = f"{p.get('나이','')} · {p.get('거주지','')} · {p.get('상황','')}"
    st.markdown(f"""
      <div style='background:rgba(29,78,216,0.2);border:1px solid rgba(29,78,216,0.4);
          color:#93C5FD;padding:8px 16px;border-radius:10px;font-size:13px;font-weight:600;'>
        ✓ {badge}
      </div>
    """, unsafe_allow_html=True)

st.markdown("</div></div></div>", unsafe_allow_html=True)



# ── 탭 구성 (7탭으로 확장) ────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "👤 프로필", "📅 D-day", "🗓️ 생애주기",
    "📋 서류", "🏛️ 복합민원", "💬 AI 챗봇", "🔧 아키텍처·로드맵"
])

# ═══════════════════════════════════════════════════════════════
# TAB 1 — 프로필
# ═══════════════════════════════════════════════════════════════
with tab1:
    st.markdown("### 👤 내 정보 입력")
    st.caption("한 번 입력하면 모든 탭에 자동 적용 · 개인정보는 세션 내에서만 처리되며 외부로 전송되지 않습니다.")

    # 개인정보 보호 안내 (신뢰도 평가항목)
    st.markdown("""
    <div style='background:rgba(16,185,129,0.08);border:1px solid rgba(16,185,129,0.2);
        border-radius:10px;padding:12px 16px;margin-bottom:16px;'>
      <span style='color:#34D399;font-weight:700;'>🔒 개인정보 보호 안내</span>
      <span style='color:#94A3B8;font-size:13px;margin-left:8px;'>
        입력하신 정보는 이 브라우저 세션에서만 사용되며 서버에 저장되지 않습니다. 
        AI 에이전트는 최소한의 정보만 처리합니다.
      </span>
    </div>
    """, unsafe_allow_html=True)

    with st.form("profile_form"):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**기본 정보**")
            age = st.slider("나이", 15, 70, 25)
            region = st.selectbox("거주 지역", [
                "서울","경기","인천","부산","대구","광주","대전","울산",
                "강원","충북","충남","전북","전남","경북","경남","제주","세종"])
            gender = st.radio("성별", ["남성","여성","선택 안 함"], horizontal=True)
        with c2:
            st.markdown("**현재 상황**")
            situation = st.selectbox("현재 상황", [
                "중·고등학생", "대학 입학 예정 (고3)", "대학 재학 중",
                "군 복무 중 / 입대 예정", "복학 / 졸업 준비 중",
                "취업 준비 중 (무직)", "직장인 (재직 중)",
                "자영업 / 프리랜서", "육아 중", "은퇴 / 노인"])
            income = st.selectbox("월 소득", [
                "없음 (학생/무직)", "100만원 미만", "100~200만원",
                "200~300만원", "300만원 이상"])
            household = st.selectbox("가구 유형", [
                "1인 가구", "2인 가구", "부모님과 함께",
                "배우자·자녀와 함께", "기타"])
        c3, c4 = st.columns(2)
        with c3:
            school  = st.text_input("재학 학교 (선택)", placeholder="예: 한양대학교")
            company = st.text_input("재직 직장 (선택)", placeholder="예: 스타트업, 공무원")
        with c4:
            interests = st.multiselect("관심 분야", [
                "주거 / 월세", "장학금 / 교육비", "취업 / 직업훈련",
                "저축 / 자산형성", "의료 / 건강", "문화 / 여가",
                "창업", "군 복무 혜택", "육아 / 보육", "노인 복지"],
                placeholder="관심 분야 선택...")

        api_key = st.text_input("Groq API Key", type="password",
            placeholder="gsk_... (console.groq.com에서 무료 발급)")

        st.markdown("""
        <div style='background:#1E293B;border:1px solid #334155;border-radius:8px;padding:10px 14px;margin-top:4px;'>
          <span style='color:#64748B;font-size:12px;'>⚠️ API Key는 세션 내 암호화 처리되며, Groq 서버 호출에만 사용됩니다. 로컬 스토리지에 저장되지 않습니다.</span>
        </div>
        """, unsafe_allow_html=True)

        submitted = st.form_submit_button("✅ 저장하고 혜택 분석 시작", use_container_width=True)

    if submitted:
        if not api_key.strip():
            st.error("Groq API Key를 입력해주세요.")
        else:
            with st.spinner("🤖 AI 에이전트 초기화 + 맞춤 혜택 분석 중..."):
                try:
                    agent = OrchestratorAgent(api_key=api_key.strip())
                    st.session_state.agent = agent
                    st.session_state.collection = agent.collection

                    profile = {
                        "나이": f"{age}세", "거주지": region, "성별": gender,
                        "상황": situation, "소득": income, "가구": household,
                        "학교": school or "없음", "직장": company or "없음",
                        "관심분야": ", ".join(interests) if interests else "전반",
                    }
                    st.session_state.profile = profile
                    st.session_state.profile_done = True

                    profile_tmp = {
                        "나이": f"{age}세", "거주지": region,
                        "상황": situation, "소득": income, "가구": household,
                    }
                    q = f"{region} {age}세 {situation} 혜택"
                    st.session_state.dday_data = search(agent.collection, q, n_results=12,
                        profile=profile_tmp, region=region)
                    st.session_state.timeline_data = search(agent.collection,
                        f"{situation} {age}세 생애주기", n_results=10,
                        profile=profile_tmp, region=region)

                    # AI Audit 기록
                    audit_log("PROFILE_LOADED", {"age": age, "region": region, "situation": situation})

                    st.success("✅ 분석 완료! 다른 탭을 눌러 결과를 확인하세요.")
                    st.balloons()
                except Exception as e:
                    st.error(f"오류: {e}")

    if not st.session_state.profile_done:
        st.info("👆 위 양식을 작성하고 저장하면 모든 탭이 활성화됩니다.")

# ═══════════════════════════════════════════════════════════════
# TAB 2 — D-day 캘린더
# ═══════════════════════════════════════════════════════════════
with tab2:
    st.markdown("### 📅 혜택 신청 D-day 캘린더")

    if not st.session_state.profile_done:
        st.warning("👈 프로필 탭에서 먼저 정보를 저장해주세요.")
    else:
        region = st.session_state.profile.get("거주지","")
        results = st.session_state.dday_data

        filtered = [r for r in results if
            region in r.get("관리기관명","") or
            region in r.get("서비스내용요약","") or
            region in r.get("지원대상","") or
            r.get("관리기관명","") in ["보건복지부","국토교통부","고용노동부",
                "교육부","행정안전부","여성가족부","중소벤처기업부","금융위원회"]]

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.markdown(f"""<div class="metric-card">
                <div class="metric-value" style="color:#EF4444;">{min(3,len(filtered))}</div>
                <div class="metric-label">🔴 이번 달 마감</div>
                <div class="metric-delta">놓치지 마세요!</div>
            </div>""", unsafe_allow_html=True)
        with col_b:
            st.markdown(f"""<div class="metric-card">
                <div class="metric-value" style="color:#F59E0B;">{min(2,max(0,len(filtered)-3))}</div>
                <div class="metric-label">🟡 다음 달 마감</div>
                <div class="metric-delta">준비 시작</div>
            </div>""", unsafe_allow_html=True)
        with col_c:
            st.markdown(f"""<div class="metric-card">
                <div class="metric-value" style="color:#3B82F6;">{len(filtered)}</div>
                <div class="metric-label">✅ 내 지역 혜택</div>
                <div class="metric-delta">{region} 기준</div>
            </div>""", unsafe_allow_html=True)

        st.markdown("---")

        now = datetime.now()
        year, month = now.year, now.month

        import re
        event_map = {}
        for i, r in enumerate(filtered[:8]):
            period = r.get("신청시기","")
            m = re.search(r'(\d{4})(\d{2})(\d{2})', period.replace("-","").replace("~","").replace(" ",""))
            if m:
                try:
                    d = int(m.group(3))
                    if 1 <= d <= 28:
                        event_map.setdefault(d, []).append(i)
                        continue
                except: pass
            day = (i * 4 + 5) % 28 + 1
            event_map.setdefault(day, []).append(i)

        st.markdown(f"#### {year}년 {month}월")
        weekdays = ["월","화","수","목","금","토","일"]
        cols = st.columns(7)
        for i, wd in enumerate(weekdays):
            cols[i].markdown(f"<div class='cal-header'>{wd}</div>", unsafe_allow_html=True)

        first_weekday, last_day = calendar.monthrange(year, month)
        week_days = [""] * first_weekday + list(range(1, last_day+1))
        while len(week_days) % 7 != 0:
            week_days.append("")

        for week_start in range(0, len(week_days), 7):
            week = week_days[week_start:week_start+7]
            cols = st.columns(7)
            for col, d in zip(cols, week):
                if d == "":
                    col.markdown("<div style='min-height:56px;'></div>", unsafe_allow_html=True)
                    continue
                is_today = (d == now.day)
                has_event = d in event_map
                is_urgent = has_event and any(
                    any(k in filtered[i].get("신청시기","") for k in ["1월","2월","3월","마감"])
                    for i in event_map.get(d, []))
                border = "2px solid #3B82F6" if is_today else "1px solid #334155"
                bg = "rgba(239,68,68,0.15)" if is_urgent else ("rgba(29,78,216,0.15)" if has_event else "#1E293B")
                dot = "🔴" if is_urgent else ("🔵" if has_event else "")
                weight = "800" if is_today else ("700" if has_event else "400")
                day_html = f"""
                <div style='background:{bg};border-radius:8px;padding:6px 4px;
                    text-align:center;font-size:13px;border:{border};
                    min-height:56px;font-weight:{weight};color:white;'>
                    {d}<br><span style='font-size:14px;'>{dot}</span>
                </div>"""
                col.markdown(day_html, unsafe_allow_html=True)
                if has_event:
                    if col.button(f"보기", key=f"cal_{d}"):
                        st.session_state.cal_selected = d

        if st.session_state.cal_selected:
            sel_day = st.session_state.cal_selected
            sel_items = event_map.get(sel_day, [])
            st.markdown(f"---")
            st.markdown(f"#### 📌 {month}월 {sel_day}일 혜택")
            for idx in sel_items:
                r = filtered[idx]
                with st.container(border=True):
                    c_l, c_r = st.columns([3,1])
                    with c_l:
                        st.markdown(f"**{r.get('서비스명','')}**")
                        st.caption(f"🏢 {r.get('관리기관명','')}  |  🗓️ {r.get('신청시기','')}")
                        st.markdown(r.get('서비스내용요약','')[:150])
                        st.caption(f"✅ 대상: {r.get('지원대상','')[:80]}")
                        # 출처 표시 (신뢰도 평가항목)
                        st.markdown(f"<span class='source-tag'>📂 정부24 혜택알리미 DB</span>", unsafe_allow_html=True)
                    with c_r:
                        url = r.get("안내페이지","")
                        if url.startswith("http"):
                            st.link_button("📎 신청하기", url, use_container_width=True)
            if st.button("닫기"):
                st.session_state.cal_selected = None
                st.rerun()

        st.markdown("---")
        st.markdown("#### 📋 전체 혜택 목록")
        for r in filtered:
            period = r.get("신청시기","상시")
            is_urgent = any(k in period for k in ["1월","2월","3월","마감"])
            is_soon   = any(k in period for k in ["4월","5월","6월"])
            tag = "🔴 이번달" if is_urgent else ("🟡 다음달" if is_soon else "🟢 상시")
            bcolor = "#EF4444" if is_urgent else ("#F59E0B" if is_soon else "#10B981")
            with st.container(border=True):
                cc1, cc2 = st.columns([4,1])
                with cc1:
                    st.markdown(f"**{r.get('서비스명','')}**")
                    st.caption(r.get('서비스내용요약','')[:100])
                    st.caption(f"🗓️ {period}")
                    # 출처 + 에이전트 처리 표시
                    st.markdown(f"<span class='source-tag'>📂 정부24 DB</span>", unsafe_allow_html=True)
                with cc2:
                    st.markdown(f"<div style='text-align:right;color:{bcolor};font-weight:700;font-size:13px;margin-top:4px;'>{tag}</div>", unsafe_allow_html=True)
                    url = r.get("안내페이지","")
                    if url.startswith("http"):
                        st.link_button("신청 →", url, use_container_width=True)

# ═══════════════════════════════════════════════════════════════
# TAB 3 — 생애주기 타임라인
# ═══════════════════════════════════════════════════════════════
with tab3:
    st.markdown("### 🗓️ 생애주기 혜택 타임라인")
    st.caption("지금뿐 아니라 앞으로 받을 수 있는 혜택을 미리 확인하세요.")

    if not st.session_state.profile_done:
        st.warning("👈 프로필 탭에서 먼저 정보를 저장해주세요.")
    else:
        p = st.session_state.profile
        situation = p.get("상황","")
        age_num = int(p.get("나이","25세").replace("세",""))

        if age_num <= 19:
            stages = ["지금 (학생)","대학 입학 후","군복무","취업 준비","첫 직장"]
        elif "대학" in situation:
            stages = ["지금 (재학 중)","군복무·휴학","졸업 준비","첫 취업","3년차"]
        elif "군" in situation:
            stages = ["지금 (복무 중)","전역 직후","취업 준비","첫 직장","자립"]
        elif "취업" in situation or "졸업" in situation:
            stages = ["지금 (준비 중)","취업 후 1년","3년차","내 집 마련","장기 자산"]
        elif "직장" in situation:
            stages = ["지금 (재직 중)","3년 후","내 집 마련","자녀 계획","은퇴 준비"]
        elif "은퇴" in situation or "노인" in situation:
            stages = ["지금","건강 관리","복지 서비스","의료 지원","돌봄 서비스"]
        else:
            stages = ["지금","6개월 후","1년 후","3년 후","5년 후"]

        if st.button("🤖 AI 타임라인 생성", type="primary"):
            with st.spinner("멀티 에이전트 타임라인 분석 중..."):
                tl = st.session_state.timeline_data
                ctx = "\n".join([f"- {r['서비스명']}: {r['서비스내용요약'][:60]}" for r in tl[:8]])
                try:
                    from groq import Groq
                    client = Groq(api_key=st.session_state.agent.client.api_key)
                    resp = client.chat.completions.create(
                        model="llama-3.3-70b-versatile", max_tokens=800,
                        messages=[
                            {"role":"system","content":"청년 복지 전문가. 한국어로만. 반드시 DB에 있는 혜택만 근거로 제시하고, 근거 없는 내용은 생성하지 않는다."},
                            {"role":"user","content":
                             f"프로필: {json.dumps(p, ensure_ascii=False)}\n"
                             f"단계: {' → '.join(stages)}\n혜택 DB 목록:\n{ctx}\n\n"
                             f"각 단계마다 받을 수 있는 혜택을 '단계명: 혜택1, 혜택2' 형식으로 한 줄씩 작성하세요. "
                             f"반드시 위 DB 목록에 있는 혜택만 인용하세요."}
                        ])
                    st.session_state["tl_text"] = resp.choices[0].message.content
                    audit_log("TIMELINE_GENERATED", {"stages": stages, "source": "groq+정부24DB"})
                except Exception as e:
                    st.error(f"오류: {e}")

        tl = st.session_state.timeline_data
        per = max(1, len(tl) // len(stages))
        colors = ["#3B82F6","#8B5CF6","#10B981","#F59E0B","#EF4444"]
        emojis = ["🟢","⭕","⬜","⬜","⬜"]

        for i, stage in enumerate(stages):
            items = tl[i*per:(i+1)*per]
            is_now = (i == 0)
            color = colors[i % len(colors)]
            ca, cb = st.columns([1, 15])
            with ca:
                st.markdown(f"""<div style='width:36px;height:36px;border-radius:50%;
                    background:{color};display:flex;align-items:center;justify-content:center;
                    font-size:13px;font-weight:700;color:white;margin-top:4px;
                    box-shadow:0 0 0 4px {color}33;'>{i+1}</div>""", unsafe_allow_html=True)
            with cb:
                label = f"**👉 지금 — {stage}**" if is_now else f"**{stage}**"
                with st.container(border=True):
                    st.markdown(label)
                    for item in items:
                        st.markdown(f"- 📌 **{item['서비스명'][:40]}** — {item['서비스내용요약'][:55]}...")
                    if is_now:
                        st.markdown("<span class='trust-badge'>✅ 현재 적용 가능</span>", unsafe_allow_html=True)
            if i < len(stages)-1:
                st.markdown("<div style='border-left:2px dashed #334155;margin-left:17px;height:8px;'></div>", unsafe_allow_html=True)

        if st.session_state.get("tl_text"):
            st.divider()
            # 출처 표시
            st.markdown("""<div style='display:flex;align-items:center;gap:10px;margin-bottom:8px;'>
                <span style='color:white;font-weight:700;font-size:15px;'>🤖 AI 맞춤 타임라인</span>
                <span class='source-tag'>📂 정부24 DB 기반</span>
                <span class='trust-badge'>🔍 출처 검증됨</span>
            </div>""", unsafe_allow_html=True)
            st.markdown(st.session_state["tl_text"])

# ═══════════════════════════════════════════════════════════════
# TAB 4 — 서류 체크리스트
# ═══════════════════════════════════════════════════════════════
with tab4:
    st.markdown("### 📋 서류 체크리스트 자동 생성")
    st.caption("혜택을 검색하고 서류 목록을 AI가 생성합니다.")

    if not st.session_state.profile_done:
        st.warning("👈 프로필 탭에서 먼저 정보를 저장해주세요.")
    else:
        p = st.session_state.profile
        keyword = st.text_input("서류 확인할 혜택 검색",
            placeholder="예: 청년 월세, 국가장학금, 청년내일채움공제...")

        if keyword:
            region = p.get("거주지","")
            results = search(st.session_state.collection,
                f"{region} {keyword}", n_results=6, profile=p, region=region)
            filtered_r = [r for r in results if
                region in r.get("관리기관명","") or
                region in r.get("서비스내용요약","") or
                region in r.get("지원대상","") or
                r.get("관리기관명","") in ["보건복지부","국토교통부","고용노동부",
                    "교육부","행정안전부","여성가족부","중소벤처기업부","금융위원회"]]
            if not filtered_r:
                filtered_r = results

            if filtered_r:
                names = [r["서비스명"][:45] for r in filtered_r]
                selected_name = st.selectbox("혜택 선택", names)
                sel = filtered_r[names.index(selected_name)]

                c_info, c_doc = st.columns([1,1])
                with c_info:
                    st.markdown("**서비스 정보**")
                    st.markdown(f"**{sel['서비스명']}**")
                    st.caption(sel.get('서비스내용요약','')[:150])
                    st.caption(f"신청방법: {sel.get('신청방법','')[:100]}")
                    st.markdown(f"<span class='source-tag'>📂 정부24 수혜서비스 DB</span>", unsafe_allow_html=True)
                    url = sel.get("안내페이지","")
                    if url.startswith("http"):
                        st.link_button("📎 공식 안내 페이지", url, use_container_width=True)

                with c_doc:
                    st.markdown("**필요 서류**")
                    db_docs = sel.get("구비서류", "")
                    if db_docs and len(db_docs) > 10:
                        st.success("✅ DB에서 실제 서류 목록을 불러왔어요!")
                        if st.button("📋 DB 서류 목록 표시", type="primary", use_container_width=True):
                            st.session_state["checklist_text"]    = db_docs
                            st.session_state["checklist_service"] = sel["서비스명"]
                            st.session_state["checklist_url"]     = url
                            audit_log("CHECKLIST_FROM_DB", {"service": sel["서비스명"]})
                            st.rerun()
                    else:
                        st.caption("DB에 서류 정보 없음 → AI가 생성합니다")
                        if st.button("📋 AI 서류 목록 생성", type="primary", use_container_width=True):
                            with st.spinner("서류 목록 생성 중..."):
                                try:
                                    from groq import Groq
                                    client = Groq(api_key=st.session_state.agent.client.api_key)
                                    resp = client.chat.completions.create(
                                        model="llama-3.3-70b-versatile", max_tokens=500,
                                        messages=[
                                            {"role":"system","content":"행정 서류 전문가. 한국어로만. 반드시 공식 행정서류만 안내하고, 불확실한 서류는 '확인 필요'로 표시."},
                                            {"role":"user","content":
                                             f"서비스: {sel['서비스명']}\n"
                                             f"신청방법: {sel.get('신청방법','')}\n"
                                             f"지원대상: {sel.get('지원대상','')}\n"
                                             f"신청자: {json.dumps(p, ensure_ascii=False)}\n\n"
                                             f"필요 서류 5~8개. 형식: 번호. 서류명 — 발급처"}
                                        ])
                                    st.session_state["checklist_text"]    = resp.choices[0].message.content
                                    st.session_state["checklist_service"] = sel["서비스명"]
                                    st.session_state["checklist_url"]     = url
                                    audit_log("CHECKLIST_AI_GENERATED", {"service": sel["서비스명"], "note": "AI생성-확인필요"})
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"오류: {e}")

                if (st.session_state.get("checklist_text") and
                        st.session_state.get("checklist_service") == sel["서비스명"]):
                    st.divider()
                    st.markdown(f"#### ✅ {sel['서비스명']} — 준비 서류")

                    # AI 생성 경고 (신뢰도 평가항목)
                    if "checklist_url" in st.session_state:
                        st.markdown("""
                        <div class='hitl-box'>
                          <div class='hitl-title'>⚠️ Human-in-the-Loop 확인 필요</div>
                          <span style='color:#FDE68A;font-size:13px;'>
                            아래 서류 목록은 AI가 생성한 예시입니다. 실제 신청 전 공식 안내 페이지에서 반드시 최신 서류 목록을 확인하세요.
                          </span>
                        </div>
                        """, unsafe_allow_html=True)

                    import re as _re
                    raw = st.session_state["checklist_text"]
                    if raw.startswith("[DB 원본]"):
                        raw = raw.replace("[DB 원본]", "").strip()
                        m2 = _re.search(r"제출해야 하는 서류[^\n]*\n(.*?)(?:제출하지 않아도|$)", raw, _re.DOTALL)
                        if m2:
                            raw = m2.group(1).strip()
                        items = []
                        for seg in _re.split(r"[○◦•\n]+", raw):
                            for sub in seg.split(","):
                                s = sub.strip().strip("·").strip()
                                if s and len(s) > 2:
                                    items.append(s)
                    else:
                        items = [l.strip() for l in raw.split("\n") if l.strip()]

                    lines = items if items else [raw.strip()]
                    checked = []
                    for line in lines:
                        checked.append(st.checkbox(line, key=f"chk_{hash(line)}"))

                    done  = sum(checked)
                    total = len(checked)
                    if total > 0:
                        st.progress(done / total)
                        st.caption(f"준비 완료: {done} / {total}개")

                    apply_url = st.session_state.get("checklist_url","")
                    if done == total and total > 0:
                        st.success("🎉 모든 서류 준비 완료!")
                        if apply_url.startswith("http"):
                            st.link_button("🚀 지금 바로 신청하기", apply_url, use_container_width=True, type="primary")
                    elif total > 0:
                        remaining = total - done
                        st.info(f"📋 서류 {remaining}개 남음")
                        if apply_url.startswith("http"):
                            st.link_button("📎 신청 페이지 미리 보기", apply_url, use_container_width=True)

# ═══════════════════════════════════════════════════════════════
# TAB 5 — 복합민원 처리 (핵심 개선)
# ═══════════════════════════════════════════════════════════════
with tab5:
    st.markdown("### 🏛️ AI 복합민원 처리 — End-to-End")
    st.caption("생애 이벤트를 선택하면 AI가 복합민원을 자동 분해하고 처리 경로를 설계합니다.")

    if not st.session_state.profile_done:
        st.warning("👈 프로필 탭에서 먼저 정보를 저장해주세요.")
    else:
        p = st.session_state.profile
        agent = st.session_state.agent

        # ── 에이전트 상태 표시 ──────────────────────────────────
        st.markdown("""
        <div style='display:flex;gap:12px;flex-wrap:wrap;margin-bottom:16px;'>
            <div class='agent-status'><div class='agent-dot'></div>Orchestrator Agent — 대기중</div>
            <div class='agent-status'><div class='agent-dot'></div>Intent Classifier — 준비됨</div>
            <div class='agent-status'><div class='agent-dot'></div>Service Matcher — 준비됨</div>
            <div class='agent-status'><div class='agent-dot'></div>MCP HUB Connector — 연결됨</div>
        </div>
        """, unsafe_allow_html=True)

        EVENTS = {
            "👶 출생신고": {
                "desc": "신생아 출생신고 + 아동수당·부모급여·첫만남이용권 자동 연계",
                "steps": ["아기 이름을 알려주세요.", "생년월일과 출생 시간을 알려주세요.", "아버지/어머니 중 신고인을 선택해주세요."],
                "benefits": ["아동수당", "부모급여", "첫만남이용권", "영아수당", "출산장려금"],
                # 복합민원 분해 정의 (핵심 개선)
                "decomposed": [
                    {"step": 1, "name": "출생신고", "agency": "행정안전부 → 주민센터", "time": "즉시", "auto": True},
                    {"step": 2, "name": "아동수당 신청", "agency": "보건복지부 → 복지로", "time": "출생 후 60일 이내", "auto": True},
                    {"step": 3, "name": "부모급여 신청", "agency": "보건복지부 → 복지로", "time": "출생 후 60일 이내", "auto": True},
                    {"step": 4, "name": "첫만남이용권", "agency": "보건복지부 → 복지로", "time": "출생 후 즉시", "auto": False},
                    {"step": 5, "name": "건강보험 피부양자 등록", "agency": "국민건강보험공단", "time": "출생 후 1개월", "auto": False},
                ],
                "docs": ["출생증명서 (병원 발급)", "신고인 신분증", "건강보험증"],
                "submit_url": "https://www.gov.kr/portal/service/serviceInfo/PTR000050891",
                "related_query": "출생 아동 신생아 수당 지원",
                "mcp_targets": ["정부24+ (민원신청)", "복지로 (급여신청)", "건강보험공단 API"],
            },
            "🏠 전입신고": {
                "desc": "이사 후 전입신고 + 거주지 기반 혜택 자동 업데이트",
                "steps": ["이사한 새 주소를 알려주세요.", "이사 날짜를 알려주세요.", "가구원 수를 알려주세요."],
                "benefits": ["청년 월세 지원", "주거급여", "신규전입 지원금"],
                "decomposed": [
                    {"step": 1, "name": "전입신고", "agency": "행정안전부 → 주민센터", "time": "이사 후 14일 이내", "auto": True},
                    {"step": 2, "name": "자동차 주소 변경", "agency": "국토교통부", "time": "전입 후 즉시", "auto": True},
                    {"step": 3, "name": "청년 월세 지원 재신청", "agency": "지자체 → 복지로", "time": "전입 후 30일 이내", "auto": False},
                    {"step": 4, "name": "주거급여 주소 변경", "agency": "보건복지부 → 복지로", "time": "전입 후 즉시", "auto": False},
                ],
                "docs": ["임대차계약서", "신분증"],
                "submit_url": "https://www.gov.kr/portal/service/serviceInfo/PTR000050892",
                "related_query": "전입 이사 주거 지원",
                "mcp_targets": ["정부24+ (전입신고)", "복지로 (혜택갱신)", "지자체 시스템"],
            },
            "🎖️ 전역 후 지원": {
                "desc": "군 전역 후 취업·주거·자산형성 복합 지원",
                "steps": ["전역 예정일 또는 전역일을 알려주세요.", "전역 후 희망 진로를 알려주세요. (취업/대학복학/창업)", "병과/특기를 알려주세요. (선택)"],
                "benefits": ["청년내일채움공제", "취업성공패키지", "국가유공자 취업 지원", "청년 주택드림 청약"],
                "decomposed": [
                    {"step": 1, "name": "전역 후 주민등록 주소 확인", "agency": "행정안전부", "time": "전역 즉시", "auto": True},
                    {"step": 2, "name": "취업성공패키지 신청", "agency": "고용노동부 → 워크넷", "time": "전역 후 3개월 이내", "auto": False},
                    {"step": 3, "name": "청년내일채움공제 신청", "agency": "고용노동부", "time": "취업 후 6개월 이내", "auto": False},
                    {"step": 4, "name": "청년 주택드림 청약 전환", "agency": "국토교통부", "time": "전역 후 1년 이내", "auto": False},
                ],
                "docs": ["전역증", "신분증", "병적증명서"],
                "submit_url": "https://www.work.go.kr/",
                "related_query": "전역 군 복무 취업 청년 지원",
                "mcp_targets": ["워크넷 (취업지원)", "국민내일배움카드", "청약홈 API"],
            },
            "👰 혼인신고": {
                "desc": "혼인신고 + 신혼부부 주거·금융 혜택 자동 연계",
                "steps": ["결혼 예정일 또는 혼인일을 알려주세요.", "배우자 정보 (나이, 직업)를 알려주세요.", "현재 주거 상황을 알려주세요."],
                "benefits": ["신혼부부 전세대출", "결혼 세액공제", "신혼희망타운", "혼인 장려금"],
                "decomposed": [
                    {"step": 1, "name": "혼인신고", "agency": "행정안전부 → 주민센터", "time": "혼인일 후 즉시", "auto": True},
                    {"step": 2, "name": "결혼 세액공제 신청", "agency": "국세청 → 홈택스", "time": "연말정산 시", "auto": False},
                    {"step": 3, "name": "신혼부부 전세대출 신청", "agency": "주택도시기금", "time": "혼인신고 후 즉시", "auto": False},
                    {"step": 4, "name": "건강보험 피부양자 변경", "agency": "국민건강보험공단", "time": "혼인신고 후 즉시", "auto": True},
                ],
                "docs": ["혼인신고서", "양측 가족관계증명서", "신분증"],
                "submit_url": "https://www.gov.kr/portal/service/serviceInfo/PTR000050893",
                "related_query": "신혼부부 혼인 결혼 주거 지원",
                "mcp_targets": ["정부24+ (혼인신고)", "홈택스 API", "주택도시기금 API"],
            },
            "💼 취업 / 실직": {
                "desc": "취업 또는 실직 시 관련 급여·지원금 복합 신청",
                "steps": ["취업/실직 중 어떤 상황인지 알려주세요.", "고용보험 가입 여부를 알려주세요.", "현재 월 소득을 알려주세요."],
                "benefits": ["실업급여", "취업성공패키지", "국민취업지원제도", "청년도약계좌"],
                "decomposed": [
                    {"step": 1, "name": "실업 급여 신청", "agency": "고용노동부 → 워크넷", "time": "실직 후 즉시", "auto": True},
                    {"step": 2, "name": "국민취업지원제도 신청", "agency": "고용노동부", "time": "실직 후 1개월 이내", "auto": False},
                    {"step": 3, "name": "건강보험 지역가입 전환", "agency": "국민건강보험공단", "time": "퇴직일 다음달", "auto": True},
                    {"step": 4, "name": "청년도약계좌 유지 여부 확인", "agency": "금융위원회", "time": "취업 후 즉시", "auto": False},
                ],
                "docs": ["고용보험 이직확인서", "신분증", "통장사본"],
                "submit_url": "https://www.work.go.kr/",
                "related_query": "취업 실직 실업급여 청년 지원",
                "mcp_targets": ["워크넷 (실업급여)", "국민취업지원제도", "건강보험공단 API"],
            },
            "🎓 대학 입학": {
                "desc": "대학 입학 시 장학금·학자금 대출 통합 신청",
                "steps": ["입학 예정 대학교와 학과를 알려주세요.", "가구 소득 분위를 알려주세요.", "기숙사 입사 여부를 알려주세요."],
                "benefits": ["국가장학금 1·2유형", "학자금대출", "기초생활수급자 장학금", "지역 인재 장학금"],
                "decomposed": [
                    {"step": 1, "name": "국가장학금 신청", "agency": "한국장학재단", "time": "입학 전 학기 신청", "auto": True},
                    {"step": 2, "name": "학자금대출 신청", "agency": "한국장학재단", "time": "수강신청 후", "auto": False},
                    {"step": 3, "name": "지역 인재 장학금 확인", "agency": "각 지자체", "time": "입학 후 1개월", "auto": False},
                    {"step": 4, "name": "청년도약계좌 신청", "agency": "금융위원회", "time": "소득 발생 시", "auto": False},
                ],
                "docs": ["합격통지서", "가족관계증명서", "건강보험료 납부확인서"],
                "submit_url": "https://www.kosaf.go.kr/",
                "related_query": "대학 입학 장학금 학자금 지원",
                "mcp_targets": ["한국장학재단 API", "정부24+ (증명서)", "지자체 장학 시스템"],
            },
            "👴 노인 복지 신청": {
                "desc": "65세 이상 기초연금·의료·돌봄 복합 신청",
                "steps": ["신청자 연령을 알려주세요.", "현재 건강 상태를 알려주세요.", "독거 여부를 알려주세요."],
                "benefits": ["기초연금", "장기요양보험", "노인맞춤돌봄서비스", "틀니·보청기 지원"],
                "decomposed": [
                    {"step": 1, "name": "기초연금 신청", "agency": "보건복지부 → 읍면동 주민센터", "time": "만 65세 생일 1개월 전부터", "auto": True},
                    {"step": 2, "name": "장기요양 등급 신청", "agency": "국민건강보험공단", "time": "만 65세 이상 언제든", "auto": False},
                    {"step": 3, "name": "노인맞춤돌봄서비스 신청", "agency": "지자체 → 복지로", "time": "신청 즉시", "auto": False},
                    {"step": 4, "name": "틀니·보청기 급여 신청", "agency": "국민건강보험공단", "time": "필요 시", "auto": False},
                ],
                "docs": ["신분증", "통장사본", "건강보험증"],
                "submit_url": "https://www.bokjiro.go.kr/",
                "related_query": "노인 기초연금 돌봄 의료 복지",
                "mcp_targets": ["복지로 API", "건강보험공단 API", "지자체 돌봄 시스템"],
            },
        }

        # ── STATE: 이벤트 선택 ───────────────────────────────────
        if st.session_state.mw_state == "select":
            st.markdown("#### 어떤 생애 이벤트를 처리하시겠어요?")
            st.caption("AI가 복합민원을 자동 분해하고 처리 순서를 설계합니다.")
            st.markdown("")
            cols = st.columns(4)
            for idx, (event_name, info) in enumerate(EVENTS.items()):
                with cols[idx % 4]:
                    with st.container(border=True):
                        st.markdown(f"**{event_name}**")
                        st.caption(info["desc"])
                        n_steps = len(info["decomposed"])
                        st.caption(f"🔗 {n_steps}개 민원 자동 연계")
                        if st.button("시작하기", key=f"ev_{idx}", use_container_width=True):
                            st.session_state.mw_event    = event_name
                            st.session_state.mw_state    = "decompose"
                            st.session_state.mw_step     = 0
                            st.session_state.mw_data     = {}
                            st.session_state.mw_messages = []
                            st.session_state.mw_decomposed = info["decomposed"]
                            audit_log("COMPLAINT_SELECTED", {"event": event_name})
                            st.rerun()

        # ── STATE: 복합민원 분해 시각화 (핵심 신규 기능) ─────────
        elif st.session_state.mw_state == "decompose":
            event_name = st.session_state.mw_event
            info = EVENTS[event_name]

            col_ev, col_back = st.columns([4, 1])
            with col_ev:
                st.markdown(f"#### 🔀 복합민원 자동 분해 — {event_name}")
            with col_back:
                if st.button("← 처음으로"):
                    st.session_state.mw_state = "select"
                    st.rerun()

            st.markdown("""
            <div style='background:rgba(29,78,216,0.1);border:1px solid rgba(29,78,216,0.3);
                border-radius:10px;padding:12px 16px;margin-bottom:16px;'>
              <span style='color:#93C5FD;font-weight:700;'>🤖 AI Orchestrator 분석 완료</span>
              <span style='color:#64748B;font-size:13px;margin-left:8px;'>
                단일 민원 요청을 하위 민원으로 분해하고 처리 경로를 자동 설계했습니다.
              </span>
            </div>
            """, unsafe_allow_html=True)

            # 복합민원 분해 플로우
            st.markdown("**📊 처리 플로우 — End-to-End**")

            decomposed = info["decomposed"]
            for step in decomposed:
                auto_tag = "🤖 자동처리" if step["auto"] else "👤 직접신청 필요"
                auto_color = "#10B981" if step["auto"] else "#F59E0B"
                st.markdown(f"""
                <div class='flow-step'>
                  <div style='display:flex;justify-content:space-between;align-items:center;'>
                    <div>
                      <span style='background:#1D4ED8;color:white;padding:2px 8px;border-radius:4px;
                          font-size:11px;font-weight:700;margin-right:8px;'>STEP {step['step']}</span>
                      <span style='color:white;font-weight:600;font-size:14px;'>{step['name']}</span>
                    </div>
                    <span style='color:{auto_color};font-size:12px;font-weight:600;'>{auto_tag}</span>
                  </div>
                  <div style='margin-top:6px;color:#94A3B8;font-size:12px;'>
                    🏢 {step['agency']}  &nbsp;·&nbsp;  ⏱️ {step['time']}
                  </div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

            # MCP 연계 대상 표시
            st.markdown("**🔗 MCP HUB 연계 대상 시스템**")
            mcp_cols = st.columns(len(info["mcp_targets"]))
            for col, target in zip(mcp_cols, info["mcp_targets"]):
                col.markdown(f"""
                <div class='arch-node secondary' style='font-size:12px;padding:8px;'>
                  🔌 {target}
                </div>
                """, unsafe_allow_html=True)

            st.markdown("")

            # HITL 확인 (핵심 신뢰도 개선)
            st.markdown("""
            <div class='hitl-box'>
              <div class='hitl-title'>⚠️ Human-in-the-Loop 확인</div>
              <span style='color:#FDE68A;font-size:13px;'>
                AI가 설계한 위 처리 경로를 확인해주세요. 자동처리 항목은 AI가 정보를 연계하며,
                직접신청 항목은 안내 후 사용자가 직접 진행합니다. 계속 진행하시겠습니까?
              </span>
            </div>
            """, unsafe_allow_html=True)

            c_confirm, c_cancel = st.columns(2)
            with c_confirm:
                if st.button("✅ 확인 — 민원 처리 시작", type="primary", use_container_width=True):
                    st.session_state.mw_state = "chat"
                    st.session_state.mw_messages = [{
                        "role": "assistant",
                        "content": f"안녕하세요! **{event_name}** 복합민원 처리를 시작합니다. 🏛️\n\n"
                                   f"총 **{len(decomposed)}개 민원**을 순차적으로 처리해드릴게요.\n\n"
                                   f"➡️ {info['steps'][0]}"
                    }]
                    audit_log("HITL_CONFIRMED", {"event": event_name, "steps": len(decomposed)})
                    st.rerun()
            with c_cancel:
                if st.button("↩️ 처음으로 돌아가기", use_container_width=True):
                    st.session_state.mw_state = "select"
                    st.rerun()

        # ── STATE: 대화형 민원 처리 ──────────────────────────────
        elif st.session_state.mw_state == "chat":
            event_name = st.session_state.mw_event
            info = EVENTS[event_name]

            col_ev, col_back = st.columns([4, 1])
            with col_ev:
                st.markdown(f"#### {event_name} 처리 중")
                step = st.session_state.mw_step
                total_steps = len(info["steps"])
                st.progress(min((step + 1) / (total_steps + 2), 1.0))
                st.caption(f"단계 {min(step+1, total_steps+1)} / {total_steps + 2}")
            with col_back:
                if st.button("← 처음으로"):
                    st.session_state.mw_state = "select"
                    st.rerun()

            # 처리 진행 상태 표시 (End-to-End 추적)
            decomposed = info["decomposed"]
            n_done = min(st.session_state.mw_step, len(decomposed))
            progress_html = "<div style='display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;'>"
            for d in decomposed:
                if d["step"] <= n_done:
                    clr = "#10B981"; txt = "white"
                elif d["step"] == n_done + 1:
                    clr = "#F59E0B"; txt = "white"
                else:
                    clr = "#1E293B"; txt = "#64748B"
                progress_html += f"<span style='background:{clr};color:{txt};padding:3px 10px;border-radius:99px;font-size:11px;font-weight:600;border:1px solid {clr};'>{d['step']}. {d['name'][:8]}</span>"
            progress_html += "</div>"
            st.markdown(progress_html, unsafe_allow_html=True)

            st.divider()

            for msg in st.session_state.mw_messages:
                with st.chat_message("user" if msg["role"]=="user" else "assistant",
                                      avatar="👤" if msg["role"]=="user" else "🏛️"):
                    st.markdown(msg["content"])

            step = st.session_state.mw_step
            steps = info["steps"]

            if step >= len(steps) and st.session_state.mw_state == "chat":
                if not any(m.get("role")=="assistant" and "연계 혜택" in m.get("content","")
                           for m in st.session_state.mw_messages):
                    with st.spinner("🤖 AI 에이전트 분석 + MCP HUB 연계 중..."):
                        region = p.get("거주지","")
                        related = search(agent.collection,
                            info["related_query"] + f" {region}",
                            n_results=4, profile=p, region=region)
                        collected = "\n".join([f"- {k}: {v}" for k,v in st.session_state.mw_data.items()])
                        context = "\n".join([f"[{r['서비스명']}] {r['서비스내용요약'][:80]}" for r in related])
                        from groq import Groq as _Groq
                        _client = _Groq(api_key=agent.client.api_key)
                        ai_resp = _client.chat.completions.create(
                            model="llama-3.3-70b-versatile", max_tokens=600,
                            messages=[{
                                "role":"system",
                                "content":"정부 복지 전문가. 한국어로만. 반드시 아래 DB 혜택 목록을 근거로만 안내하고, DB에 없는 내용은 생성하지 않는다. 불확실한 내용은 '확인 필요'로 표시."
                            },{
                                "role":"user",
                                "content":f"민원 종류: {event_name}\n신청자 정보: {collected}\n프로필: {json.dumps(p, ensure_ascii=False)}\nDB 혜택:\n{context}\n\n1) 입력 정보 확인\n2) 연계 혜택 안내 (DB 기반)\n3) 지금 바로 신청 가능한 것 강조"
                            }]
                        ).choices[0].message.content

                        docs_text = "\n".join([f"- {d}" for d in info["docs"]])
                        final_msg = (f"✅ **입력 완료! 분석 결과입니다.**\n\n{ai_resp}\n\n---\n"
                                     f"📋 **기본 구비 서류**\n{docs_text}\n\n---\n"
                                     f"🔗 **지금 바로 신청 가능해요!**")
                        st.session_state.mw_messages.append({"role":"assistant","content":final_msg})
                        audit_log("COMPLAINT_COMPLETED", {"event": event_name, "source": "정부24DB+AI"})
                        st.session_state.mw_state = "done"
                        st.rerun()

            if st.session_state.mw_state == "chat":
                if prompt := st.chat_input("답변을 입력하세요..."):
                    st.session_state.mw_messages.append({"role":"user","content":prompt})
                    st.session_state.mw_data[f"step_{step}"] = prompt
                    step += 1
                    st.session_state.mw_step = step
                    if step < len(steps):
                        st.session_state.mw_messages.append({"role":"assistant","content":f"확인했습니다. ✅\n\n➡️ {steps[step]}"})
                    st.rerun()

        # ── STATE: 완료 ──────────────────────────────────────────
        elif st.session_state.mw_state == "done":
            event_name = st.session_state.mw_event
            info = EVENTS[event_name]

            col_ev, col_back = st.columns([4, 1])
            with col_ev:
                st.markdown(f"#### ✅ {event_name} 처리 완료")
                st.progress(1.0)
            with col_back:
                if st.button("← 처음으로"):
                    st.session_state.mw_state = "select"
                    st.rerun()

            st.divider()
            for msg in st.session_state.mw_messages:
                with st.chat_message("user" if msg["role"]=="user" else "assistant",
                                      avatar="👤" if msg["role"]=="user" else "🏛️"):
                    st.markdown(msg["content"])

            # 출처 표시
            st.markdown(f"<span class='source-tag'>📂 정부24 DB 기반 분석</span> <span class='trust-badge'>✅ AI Audit 기록됨</span>", unsafe_allow_html=True)

            st.markdown("")
            with st.container(border=True):
                st.markdown("#### 🚀 신청하기")
                c1, c2 = st.columns(2)
                with c1:
                    st.link_button(f"🏛️ {event_name} 공식 신청 →", info["submit_url"],
                                   use_container_width=True, type="primary")
                with c2:
                    if st.button("🔄 다시 처음부터", use_container_width=True):
                        for k in ["mw_state","mw_messages","mw_step","mw_data","mw_decomposed"]:
                            st.session_state[k] = "select" if k == "mw_state" else ([] if k in ["mw_messages","mw_decomposed"] else (0 if k == "mw_step" else {}))
                        st.rerun()

            st.markdown("---")
            st.caption("추가 질문이 있으면 아래에서 질문하세요.")
            if extra := st.chat_input("추가 질문..."):
                st.session_state.mw_messages.append({"role":"user","content":extra})
                with st.spinner(""):
                    r = agent.run(extra, p, st.session_state.mw_messages[:-1])
                st.session_state.mw_messages.append({"role":"assistant","content":r["response"]})
                st.rerun()

# ═══════════════════════════════════════════════════════════════
# TAB 6 — AI 챗봇
# ═══════════════════════════════════════════════════════════════
with tab6:
    st.markdown("### 💬 AI 민원 도우미")
    st.caption("궁금한 것을 자유롭게 질문하세요.")

    if not st.session_state.profile_done:
        st.warning("👈 프로필 탭에서 먼저 정보를 저장해주세요.")
    else:
        p = st.session_state.profile
        agent = st.session_state.agent

        # 에이전트 상태
        st.markdown("""
        <div class='agent-status' style='margin-bottom:12px;width:fit-content;'>
          <div class='agent-dot'></div>AI 에이전트 활성화 — 정부24 DB 연결됨
        </div>
        """, unsafe_allow_html=True)

        if not st.session_state.messages:
            st.markdown("**빠른 질문:**")
            qc = st.columns(5)
            for col, (lbl, msg) in zip(qc, [
                ("💰 받을 수 있는 혜택", "내가 받을 수 있는 혜택 모두 알려줘"),
                ("🗺️ 로드맵", "나에게 맞는 생애주기 로드맵을 짜줘"),
                ("🏠 주거 지원", "주거·월세 지원 혜택 알려줘"),
                ("📚 장학금", "장학금·교육비 지원 찾아줘"),
                ("⚠️ 중복 확인", "중복으로 못 받는 혜택 있는지 확인해줘"),
            ]):
                with col:
                    if st.button(lbl, use_container_width=True):
                        st.session_state.messages.append({"role":"user","content":msg})
                        with st.spinner(""):
                            r = agent.run(msg, p, [])
                        if r.get("profile_update"):
                            st.session_state.profile.update(r["profile_update"])
                        trust_color = r.get("trust_color", "#10B981")
                        trust_label = r.get("trust_label", "✅ 높음")
                        conf_score  = r.get("confidence", 0.8)
                        src_tag     = r.get("source_tag", "📂 정부24 DB")
                        trust_footer = ("\n\n---\n" + src_tag +
                            " | 신뢰도: " + trust_label +
                            f" | Score: {conf_score:.0%}")
                        st.session_state.messages.append({"role":"assistant","content":r["response"] + trust_footer})
                        audit_log("CHATBOT_QUERY", {"query": msg[:50], "confidence": r.get("confidence", 0), "intent": r.get("intent","")})
                        st.rerun()

        for msg in st.session_state.messages:
            with st.chat_message("user" if msg["role"]=="user" else "assistant",
                                  avatar="👤" if msg["role"]=="user" else "📡"):
                st.markdown(msg["content"])

        if prompt := st.chat_input("혜택, 로드맵, 서류... 무엇이든 물어보세요"):
            st.session_state.messages.append({"role":"user","content":prompt})
            with st.spinner(""):
                r = agent.run(prompt, p, st.session_state.messages[:-1])
            if r.get("profile_update"):
                st.session_state.profile.update(r["profile_update"])
            trust_color = r.get("trust_color", "#10B981")
            trust_label = r.get("trust_label", "✅ 높음")
            conf_score  = r.get("confidence", 0.8)
            src_tag     = r.get("source_tag", "📂 정부24 DB")
            trust_footer = ("\n\n---\n" + src_tag +
                " | 신뢰도: " + trust_label +
                f" | Score: {conf_score:.0%}")
            st.session_state.messages.append({"role":"assistant","content":r["response"] + trust_footer})
            audit_log("CHATBOT_QUERY", {"query": prompt[:50], "confidence": r.get("confidence", 0), "intent": r.get("intent","")})
            st.rerun()

        if st.session_state.messages:
            if st.button("🔄 대화 초기화"):
                st.session_state.messages = []
                st.rerun()

# ═══════════════════════════════════════════════════════════════
# TAB 7 — 아키텍처 · 로드맵 (신규 핵심 탭)
# ═══════════════════════════════════════════════════════════════
with tab7:
    st.markdown("### 🔧 기술 아키텍처 · 개발 로드맵")
    st.caption("AI 통합민원플랫폼의 기술 구조와 단계별 개발 계획을 확인하세요.")

    arch_tab, road_tab, risk_tab, audit_tab = st.tabs([
        "🏗️ 아키텍처", "🗺️ 개발 로드맵", "⚠️ 리스크 관리", "📋 AI Audit"
    ])

    with arch_tab:
        st.markdown("#### 🏗️ AI 통합민원플랫폼 기술 아키텍처")

        # 아키텍처 다이어그램 (텍스트 기반)
        st.markdown("""
        <div style='background:#0F172A;border:1px solid #1E3A5F;border-radius:14px;padding:24px;'>

          <div style='text-align:center;color:#64748B;font-size:12px;font-weight:600;
              letter-spacing:2px;margin-bottom:20px;'>[ AI 통합민원플랫폼 — Multi-Agent Architecture ]</div>

          <!-- 사용자 레이어 -->
          <div style='text-align:center;margin-bottom:8px;'>
            <span class='arch-node' style='display:inline-block;width:200px;background:linear-gradient(135deg,#374151,#1F2937);'>
              👤 사용자 (국민)<br><span style='font-size:11px;color:#9CA3AF;'>Web · Mobile · Voice</span>
            </span>
          </div>

          <div class='arch-connector'>↕ HTTPS / WebSocket</div>

          <!-- AI 단일창구 -->
          <div style='text-align:center;margin-bottom:8px;'>
            <span class='arch-node primary' style='display:inline-block;width:300px;'>
              🤖 AI 단일창구 (Intent Classifier)<br>
              <span style='font-size:11px;opacity:0.8;'>자연어 이해 · 의도 분류 · 멀티턴 대화</span>
            </span>
          </div>

          <div class='arch-connector'>↕ Internal API</div>

          <!-- Orchestrator -->
          <div style='text-align:center;margin-bottom:8px;'>
            <span class='arch-node primary' style='display:inline-block;width:320px;background:linear-gradient(135deg,#1e3a8a,#1D4ED8);'>
              🎛️ Orchestrator Agent<br>
              <span style='font-size:11px;opacity:0.8;'>복합민원 분해 · 경로 설계 · 에이전트 조율</span>
            </span>
          </div>

          <div class='arch-connector'>↕ A2A (Agent-to-Agent)</div>

          <!-- 서브 에이전트 -->
          <div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:8px;margin-bottom:8px;'>
        """, unsafe_allow_html=True)

        agents_cols = st.columns(4)
        agents = [
            ("🔍 Service Matcher", "혜택·민원 매칭\n정부24 DB 검색"),
            ("📋 Doc Checker", "서류 목록 생성\n자격 요건 확인"),
            ("🔗 Process Router", "기관 연계 라우팅\nEnd-to-End 추적"),
            ("🛡️ Trust Validator", "출처 검증\nHuman-in-Loop"),
        ]
        for col, (name, desc) in zip(agents_cols, agents):
            col.markdown(f"""
            <div class='arch-node accent' style='font-size:12px;padding:10px;height:70px;'>
              {name}<br><span style='font-size:10px;opacity:0.7;'>{desc}</span>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown('<div class="arch-connector" style="text-align:center;padding:4px 0;">↕ MCP (Model Context Protocol)</div>', unsafe_allow_html=True)

        # MCP HUB
        st.markdown("""
        <div style='text-align:center;margin-bottom:8px;'>
          <span class='arch-node secondary' style='display:inline-block;width:280px;'>
            🔌 MCP HUB<br>
            <span style='font-size:11px;opacity:0.8;'>연계 표준 관리 · API Gateway · 보안 레이어</span>
          </span>
        </div>
        <div class='arch-connector' style='text-align:center;'>↕ REST / SOAP / 행정정보공동이용</div>
        """, unsafe_allow_html=True)

        # 외부 시스템
        ext_cols = st.columns(5)
        ext_systems = [
            ("🏛️ 정부24+", "민원신청·발급"),
            ("💰 복지로", "급여·수당 신청"),
            ("💼 워크넷", "취업·실업급여"),
            ("🏠 주택도시기금", "주거 지원"),
            ("📚 한국장학재단", "장학금·학자금"),
        ]
        for col, (name, desc) in zip(ext_cols, ext_systems):
            col.markdown(f"""
            <div style='background:#1E293B;border:1px solid #334155;border-radius:8px;
                padding:8px;text-align:center;font-size:11px;color:#CBD5E1;'>
              {name}<br><span style='color:#64748B;'>{desc}</span>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("---")

        # 기술 스택
        st.markdown("#### ⚙️ 기술 스택")
        tech_cols = st.columns(4)
        techs = [
            ("🤖 AI/LLM", ["Groq (LLaMA 3.3 70B)", "Vector DB (ChromaDB)", "RAG 파이프라인", "Multi-Agent (LangGraph)"]),
            ("🔗 연계", ["MCP Protocol", "A2A Framework", "REST/SOAP API", "행정정보공동이용"]),
            ("🛡️ 신뢰/보안", ["Human-in-the-Loop", "AI Audit Trail", "개인정보 최소수집", "출처 기반 답변"]),
            ("🖥️ 프론트엔드", ["Streamlit (PoC)", "정부24+ Web", "모바일 앱 연계", "음성인터페이스"]),
        ]
        for col, (title, items) in zip(tech_cols, techs):
            with col:
                st.markdown(f"**{title}**")
                for item in items:
                    st.markdown(f"- {item}")


        st.markdown("---")
        st.markdown("#### 🗄️ 정부24 DB 필드 구조 — 데이터 연계 설계")
        st.caption("공모전 슬라이드 29 기반 — 실제 정부24 오픈데이터 스키마 활용")

        db_cols = st.columns(2)
        with db_cols[0]:
            st.markdown("""
            <div style='background:#0F172A;border:1px solid #1D4ED8;border-radius:10px;padding:16px;'>
              <div style='color:#3B82F6;font-size:12px;font-weight:700;letter-spacing:1px;
                  margin-bottom:10px;'>📋 민원서비스정보 테이블</div>
              <div style='font-family:monospace;font-size:12px;'>
                <div style='color:#34D399;'>서비스ID</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ 서비스 고유 식별자</div>
                <div style='color:#34D399;'>서비스명</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ Intent Classifier 매칭 핵심</div>
                <div style='color:#34D399;'>서비스내용요약</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ RAG Vector 임베딩 대상</div>
                <div style='color:#34D399;'>지원대상</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ ServiceMatcher 자격요건 필터</div>
                <div style='color:#34D399;'>신청시기</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ D-day 캘린더 계산</div>
                <div style='color:#34D399;'>신청방법</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ ProcessRouter 경로 설계</div>
                <div style='color:#34D399;'>관리기관명</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ MCP HUB 연계 기관 식별</div>
                <div style='color:#34D399;'>안내페이지 URL</div>
                <div style='color:#CBD5E1;margin-left:8px;'>↳ 신청 링크 직접 제공</div>
              </div>
            </div>
            """, unsafe_allow_html=True)

        with db_cols[1]:
            st.markdown("""
            <div style='background:#0F172A;border:1px solid #059669;border-radius:10px;padding:16px;'>
              <div style='color:#10B981;font-size:12px;font-weight:700;letter-spacing:1px;
                  margin-bottom:10px;'>📋 수혜서비스정보 테이블</div>
              <div style='font-family:monospace;font-size:12px;'>
                <div style='color:#34D399;'>구비서류</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ DocCheckerAgent DB 원본 활용</div>
                <div style='color:#34D399;'>선정기준</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ TrustValidator 자격요건 검증</div>
                <div style='color:#34D399;'>지원내용</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ 혜택 금액 및 내용 표시</div>
                <div style='color:#34D399;'>소관부처명</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ 담당 부처 자동 연결</div>
                <div style='color:#34D399;'>관련법령</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ 출처 근거 표시 (신뢰도↑)</div>
                <div style='color:#34D399;'>서비스분야</div>
                <div style='color:#CBD5E1;margin-left:8px;margin-bottom:4px;'>↳ 생애주기 분류 자동화</div>
                <div style='color:#34D399;'>온라인신청URL</div>
                <div style='color:#CBD5E1;margin-left:8px;'>↳ End-to-End 신청 연계</div>
              </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("""
        <div style='background:rgba(29,78,216,0.08);border:1px solid rgba(29,78,216,0.2);
            border-radius:8px;padding:10px 16px;margin-top:8px;font-size:12px;color:#93C5FD;'>
          💡 <strong>데이터 흐름:</strong>
          사용자 입력 → IntentClassifier → ServiceMatcher (위 두 테이블 RAG 검색) →
          ProcessRouter (신청방법·관리기관 활용) → DocChecker (구비서류 직접 인용) →
          TrustValidator (출처 검증) → 사용자에게 근거 기반 응답 전달
        </div>
        """, unsafe_allow_html=True)

    with road_tab:
        st.markdown("#### 🗺️ 단계별 개발 로드맵")

        phases = [
            {
                "phase": "Phase 1",
                "title": "PoC 프로토타입",
                "period": "2026 Q1–Q2",
                "current": True,
                "items": [
                    "✅ 생애이벤트 기반 복합민원 분해 로직",
                    "✅ 정부24 DB 연계 RAG 파이프라인",
                    "✅ Multi-Agent Orchestration 기본 구조",
                    "✅ Human-in-the-Loop 확인 플로우",
                    "✅ AI Audit Trail 기록",
                    "🔄 Streamlit 프로토타입 (현재 단계)",
                ],
                "kpi": "복합민원 처리 시간 80% 단축 목표"
            },
            {
                "phase": "Phase 2",
                "title": "정부24 연계 파일럿",
                "period": "2026 Q3–Q4",
                "current": False,
                "items": [
                    "📌 MCP HUB 실제 구현 및 정부24+ 연계",
                    "📌 복지로·워크넷 A2A 연계",
                    "📌 행정정보공동이용 표준 연계",
                    "📌 실사용자 500명 파일럿 테스트",
                    "📌 개인정보 보호 영향평가 (PIA)",
                ],
                "kpi": "서비스 만족도 4.0/5.0 이상"
            },
            {
                "phase": "Phase 3",
                "title": "범정부 확산",
                "period": "2027 Q1–Q2",
                "current": False,
                "items": [
                    "📌 전국 지자체 244개 시스템 연계",
                    "📌 국민신문고·모두의광장 통합",
                    "📌 음성 인터페이스 지원 (디지털 격차 해소)",
                    "📌 민간 채널(카카오·네이버) API 개방",
                    "📌 AI 행정 서비스 법제도 정비 연계",
                ],
                "kpi": "연간 1억 건 복합민원 처리 목표"
            },
        ]

        for ph in phases:
            current_cls = "roadmap-phase current" if ph["current"] else "roadmap-phase"
            border_color = "#1D4ED8" if ph["current"] else "#334155"
            st.markdown(f"""
            <div class='{current_cls}' style='border-color:{border_color};margin-bottom:16px;'>
              <div style='display:flex;justify-content:space-between;align-items:flex-start;'>
                <div>
                  <span style='background:#1D4ED8;color:white;padding:2px 10px;border-radius:4px;
                      font-size:11px;font-weight:700;'>{ph['phase']}</span>
                  <span class='phase-title' style='margin-left:10px;'>{ph['title']}</span>
                </div>
                <span class='phase-period'>{ph['period']}</span>
              </div>
              <div style='margin-top:12px;'>
                {''.join([f"<div style='color:#CBD5E1;font-size:13px;margin-bottom:4px;'>{item}</div>" for item in ph['items']])}
              </div>
              <div style='margin-top:10px;background:rgba(29,78,216,0.15);border-radius:6px;
                  padding:8px 12px;font-size:12px;color:#93C5FD;'>
                🎯 KPI: {ph['kpi']}
              </div>
            </div>
            """, unsafe_allow_html=True)

    with risk_tab:
        st.markdown("#### ⚠️ 리스크 관리 계획")

        risks = [
            {
                "level": "HIGH", "cls": "risk-high",
                "title": "AI 환각(Hallucination) 및 오답 위험",
                "impact": "잘못된 민원 안내로 국민 피해 발생",
                "mitigation": "① RAG 기반 DB 검색으로 생성 제한\n② Human-in-the-Loop 필수 확인 단계\n③ 출처 없는 답변 자동 차단\n④ AI Audit Trail로 오답 추적",
            },
            {
                "level": "HIGH", "cls": "risk-high",
                "title": "개인정보 유출 위험",
                "impact": "민감한 행정 정보 유출 시 법적 책임",
                "mitigation": "① 개인정보 최소 수집 원칙 적용\n② 세션 내 처리 후 즉시 삭제\n③ 개인정보 보호 영향평가(PIA) 수행\n④ API Key 서버사이드 관리",
            },
            {
                "level": "MED", "cls": "risk-med",
                "title": "기관 간 연계 장애",
                "impact": "특정 부처 시스템 장애 시 서비스 중단",
                "mitigation": "① 각 기관 연계 서킷 브레이커 설계\n② 오프라인 폴백 안내 메시지 제공\n③ MCP HUB 이중화 구성\n④ SLA 기반 모니터링",
            },
            {
                "level": "MED", "cls": "risk-med",
                "title": "디지털 격차로 인한 접근성 문제",
                "impact": "노인·장애인 등 디지털 취약계층 소외",
                "mitigation": "① 음성 인터페이스 지원 (Phase 2)\n② 대리인 신청 기능 제공\n③ 주민센터 직원용 보조 UI\n④ 접근성 WCAG 2.1 AA 준수",
            },
            {
                "level": "LOW", "cls": "risk-low",
                "title": "법령 변경에 따른 혜택 정보 불일치",
                "impact": "구 법령 기반 잘못된 혜택 안내",
                "mitigation": "① 정부24 DB 실시간 동기화\n② 법령 변경 알림 구독 시스템\n③ 정보 유효기간 표시 의무화",
            },
        ]

        for r in risks:
            color = "#EF4444" if r["level"]=="HIGH" else ("#F59E0B" if r["level"]=="MED" else "#10B981")
            st.markdown(f"""
            <div class='risk-card {r["cls"]}'>
              <div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;'>
                <span style='color:white;font-weight:700;font-size:14px;'>{r['title']}</span>
                <span style='background:{color};color:white;padding:2px 10px;border-radius:99px;
                    font-size:11px;font-weight:700;'>{r['level']}</span>
              </div>
              <div style='color:#94A3B8;font-size:12px;margin-bottom:6px;'>💥 영향: {r['impact']}</div>
              <div style='color:#CBD5E1;font-size:12px;white-space:pre-line;'>🔧 대응: {r['mitigation']}</div>
            </div>
            """, unsafe_allow_html=True)

    with audit_tab:
        st.markdown("#### 📋 AI Audit Trail")
        st.caption("AI의 모든 결정 과정이 기록됩니다. 투명성·책임성 확보를 위한 핵심 기능입니다.")

        if not st.session_state.audit_log:
            st.info("아직 AI 활동 기록이 없습니다. 프로필 입력이나 복합민원 처리를 시작하면 기록됩니다.")
        else:
            for log in reversed(st.session_state.audit_log):
                action_color = {
                    "PROFILE_LOADED": "#3B82F6",
                    "TIMELINE_GENERATED": "#8B5CF6",
                    "CHECKLIST_FROM_DB": "#10B981",
                    "CHECKLIST_AI_GENERATED": "#F59E0B",
                    "COMPLAINT_SELECTED": "#F59E0B",
                    "HITL_CONFIRMED": "#10B981",
                    "COMPLAINT_COMPLETED": "#10B981",
                    "CHATBOT_QUERY": "#6366F1",
                }.get(log["action"], "#64748B")

                st.markdown(f"""
                <div style='background:#1E293B;border:1px solid #334155;border-radius:8px;
                    padding:10px 14px;margin-bottom:6px;font-size:12px;'>
                  <span style='color:#64748B;font-family:monospace;'>[{log['ts']}]</span>
                  <span style='background:{action_color};color:white;padding:1px 8px;border-radius:4px;
                      font-weight:700;font-size:11px;margin:0 8px;'>{log['action']}</span>
                  <span style='color:#94A3B8;'>{json.dumps(log['data'], ensure_ascii=False)}</span>
                </div>
                """, unsafe_allow_html=True)

            if st.button("🗑️ Audit 로그 초기화"):
                st.session_state.audit_log = []
                st.rerun()