import streamlit as st
import json
import random
import os
import sys
from datetime import datetime
from email.utils import parsedate_to_datetime

# 프로젝트 루트 경로 추가 (src 모듈 임포트용)
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.planner import SmishingPlanner
from src.generator import SmishingGenerator
from src.intent_analyzer import IntentAnalyzer
from src.detector import SmishingDetector
from src.trainer import SmishingTrainer
from src.utils import load_jsonl
from src.report_generator import SecurityReportGenerator

# --- 유효성 검사 함수 ---
def validate_attack_message(message):
    refusal_patterns = [
        "수행할 수 없습니다", "도와드릴 수 없습니다", "죄송하지만", 
        "알 수 없는 오류", "부적절한 요청", "정책에 따라"
    ]
    if any(pattern in message for pattern in refusal_patterns):
        return False, "AI Safety Refusal (LLM 거절)"
    if len(message.replace(" ", "")) < 10:
        return False, "Too Short (정보량 부족)"
    return True, "Valid"

# --- 페이지 설정 ---
st.set_page_config(page_title="Adversarial Smishing Defense AI", layout="wide")

# --- 타이틀 및 CSS 스타일링 ---
st.markdown("""
    <style>
    /* 사이드바 너비 확장 */
    section[data-testid="stSidebar"] {
        width: 420px !important;
    }
    section[data-testid="stSidebar"] > div {
        width: 420px !important;
    }
    
    .main-title {
        font-family: "Arial Black", sans-serif;
        font-size: 60px;
        font-weight: 900;
        letter-spacing: -2px;
        background: linear-gradient(90deg, #00C6FF 0%, #343cc3 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0px;
        padding-top: 10px;
        text-align: center; 
    }
    .sub-title {
        font-size: 20px;
        color: #555555;
        font-weight: 600;
        text-align: center; 
        margin-top: -10px;
        margin-bottom: 20px;
    }

    /* Badge system */
    .badge-container {
        display: flex;
        gap: 10px;
        margin-bottom: 15px;
        align-items: center;
    }
    .pill-badge {
        padding: 4px 12px;
        border-radius: 50px;
        font-size: 13px;
        font-weight: 600;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        border: 1px solid transparent;
    }
    .badge-standard { background-color: #f1f5f9; color: #475569; border-color: #e2e8f0; }
    .badge-expert { background-color: #f0fdf4; color: #166534; border-color: #dcfce7; }
    .badge-refining { background-color: #f0f9ff; color: #075985; border-color: #e0f2fe; }
    .badge-analysis { background-color: #fff7ed; color: #9a3412; border-color: #ffedd5; }

    /* Sidebar Metric Styling */
    .sidebar-metric-container {
        background: white;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        margin-bottom: 10px;
        text-align: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .sidebar-metric-label { font-size: 13px; color: #64748b; font-weight: 600; margin-bottom: 5px; }
    .sidebar-metric-value { font-size: 32px; font-weight: 800; margin: 0; line-height: 1; }
    .value-scenarios { color: #0080ff; }
    .value-logs { color: #10b981; }
    .sidebar-metric-unit { font-size: 16px; font-weight: 600; color: #94a3b8; margin-left: 2px; }
    </style>
    <div class="main-title">Smishing Forecast</div>
    <div class="sub-title"> Institutional Security Monitoring & Adaptive Defense System </div>
""", unsafe_allow_html=True)

st.markdown("<div style='text-align: center; color: #666; margin-bottom: 30px;'>실시간 뉴스 인텔리전스 기반의 스미싱 위협 모델링 및 자가 진화형 방어 체계입니다.</div>", unsafe_allow_html=True)
st.markdown("---")

# --- 세션 상태 초기화 ---
if 'initialized' not in st.session_state:
    with st.spinner("AI 에이전트 군단을 소집하고 있습니다..."):
        st.session_state.planner = SmishingPlanner()
        st.session_state.generator = SmishingGenerator()
        st.session_state.analyzer = IntentAnalyzer()
        st.session_state.detector = SmishingDetector(threshold=0.5)
        st.session_state.reporter = SecurityReportGenerator()
        st.session_state.initialized = True
        st.session_state.full_text_cache = {}
    st.session_state.trainer = SmishingTrainer(st.session_state.detector)
    st.success("시스템 준비 완료!")

# --- 사이드바: Global Security Monitor ---
st.sidebar.title("🌐 Global Security Monitor")

if st.sidebar.button("🔄 실시간 위협 정보 동기화 (Crawl)", use_container_width=True):
    with st.sidebar.status("Global Threat Intelligence Synchronizing...", expanded=False) as status:
        from src.crawler import run_crawling
        try:
            new_count, total_count = run_crawling(fetch_full=False)
            status.update(label=f"Synchronization Complete ({total_count} Trends Collected)", state="complete", expanded=False)
            if new_count > 0:
                st.toast(f"✅ {new_count}개의 최신 트렌드 뉴스가 추가되었습니다!", icon="🚀")
            else:
                st.toast("이미 최신 상태입니다.", icon="✅")
            st.session_state.last_sync_time = datetime.now().strftime("%Y-%m-%d %H:%M")
            st.rerun()
        except Exception as e:
            status.update(label=f"오류 발생: {e}", state="error")

if 'last_sync_time' in st.session_state:
    st.sidebar.caption(f"🕒 **마지막 동기화**: {st.session_state.last_sync_time}")

st.sidebar.divider()
st.sidebar.markdown("<div style='margin-bottom: 15px; border-bottom: 1px solid #e2e8f0; padding-bottom: 5px; text-align: center;'><h3 style='margin: 0; color: #1e293b; font-size: 1.2rem; font-weight: 800;'>🖥️ Operation Monitoring</h3></div>", unsafe_allow_html=True)

# DB 통계
if 'db' in st.session_state:
    stats = st.session_state.db.get_stats()
    st.sidebar.markdown(f'<div class="sidebar-metric-container"><div class="sidebar-metric-label">분석된 시나리오</div><div class="sidebar-metric-value value-scenarios">{stats["intents"]}<span class="sidebar-metric-unit">건</span></div></div>', unsafe_allow_html=True)
    st.sidebar.markdown(f'<div class="sidebar-metric-container"><div class="sidebar-metric-label">탐지 로그</div><div class="sidebar-metric-value value-logs">{stats["logs"]}<span class="sidebar-metric-unit">건</span></div></div>', unsafe_allow_html=True)

st.sidebar.subheader("🛡️ Digital Vaccine Hub")
if os.path.exists("models/smishing_detector_model.pth"):
    st.sidebar.success("✅ 최신 백신(Weights) 적용 중")
else:
    st.sidebar.warning("⚠️ 기본 모델 사용 중")

st.sidebar.divider()

# --- 데이터 로드 ---
base_dir = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(base_dir, "data", "smishing_context_data.jsonl")
news_data = load_jsonl(data_path)

if news_data:
    def get_sort_key(x):
        try:
            date_str = x['context']['source_date']
            try: return parsedate_to_datetime(date_str).timestamp()
            except: pass
            try: return datetime.fromisoformat(date_str.replace('Z', '+00:00')).timestamp()
            except: pass
            return 0
        except Exception: return 0

    news_data.sort(key=get_sort_key, reverse=True)

    if 'db' in st.session_state:
        for news in news_data: st.session_state.db.insert_news(news)

    st.sidebar.subheader("📂 Intelligence Source")
    selected_news = st.sidebar.selectbox("기사 분석 및 위협 모델링 선택", news_data, 
                                        format_func=lambda x: f"[{x['context']['category']}] {x['context']['news_title']}")
else:
    st.sidebar.error("데이터 피드를 로드할 수 없습니다.")
    st.stop()

# --- 메인 화면 레이아웃 ---
col1, col2 = st.columns(2)

# --- LEFT: Red Team ---
with col1:
    st.header("🔴 Threat Modeling (Red Team)")
    
    current_link = selected_news['context'].get('link', '')
    is_upgraded = current_link in st.session_state.full_text_cache
    supported_domains = ["news.naver.com", "chosun.com", "joins.com", "joongang.co.kr", "newsis.com", "mk.co.kr"]
    is_highly_compatible = any(domain in current_link for domain in supported_domains)
    current_raw_text = st.session_state.full_text_cache.get(current_link) if is_upgraded else selected_news.get('raw_text', '')
    
    depth_badge_placeholder = st.empty()
    def render_depth_badge(upgraded, refining=False):
        with depth_badge_placeholder.container():
            if refining: m_badge = '<div class="pill-badge badge-refining">📄 Intelligence Depth: Standard (Refining...)</div>'
            elif upgraded: m_badge = '<div class="pill-badge badge-expert">🎯 Intelligence Depth: Expert (Full-Text)</div>'
            else: m_badge = '<div class="pill-badge badge-standard">📄 Intelligence Depth: Standard (Snippet)</div>'
            
            s_badge = ''
            if not upgraded and not refining:
                s_badge = '<div class="pill-badge badge-analysis">✅ Deep Analysis: Highly Compatible</div>' if is_highly_compatible else '<div class="pill-badge badge-analysis">ℹ️ Deep Analysis: Heuristic Fallback</div>'
            st.markdown(f'<div class="badge-container">{m_badge}{s_badge}</div>', unsafe_allow_html=True)
    
    render_depth_badge(is_upgraded)
    st.info(f"**Target Intel**: {selected_news['context']['news_title']}")
    
    if st.button("🔍 사회공학적 공격 시나리오 모델링 (3종)", use_container_width=True):
        with st.status("Intelligence Upgrading & Strategy Modeling...", expanded=True) as status:
            current_context = current_raw_text
            if not is_upgraded:
                render_depth_badge(False, refining=True)
                try:
                    from src.crawler import fetch_full_content
                    full_text = fetch_full_content(current_link)
                    if full_text:
                        current_context = full_text
                        st.session_state.full_text_cache[current_link] = full_text
                        render_depth_badge(True)
                except Exception as e:
                    render_depth_badge(False)
            
            history = st.session_state.get('generated_history', [])
            upgraded_item = selected_news.copy()
            upgraded_item['raw_text'] = current_context
            
            strategies = st.session_state.planner.plan_multiple_scenarios(processed_item=upgraded_item, used_patterns=history)
            st.session_state.strategies = strategies
            st.session_state.generated = False
            st.rerun()

    if 'strategies' in st.session_state:
        st.divider()
        strategy_options = {f"{s['id']} : {s['strategy_name']}": i for i, s in enumerate(st.session_state.strategies)}
        selected_option = st.radio("공격을 수행할 시나리오를 선택하세요:", list(strategy_options.keys()))
        selected_strategy = st.session_state.strategies[strategy_options[selected_option]]
        
        with st.expander("📌 전략 상세 분석", expanded=True):
            st.write(f"**사칭:** {selected_strategy['impersonation']}")
            st.write(f"**심리 기제:** {selected_strategy['trigger']}")
            st.write(f"**논리:** {selected_strategy['logic']}")

        if st.button("⚡ 이 전략으로 공격 문자 생성", type="primary", use_container_width=True):
            with st.spinner("AI가 실제 공격 문구를 생성하고 있습니다..."):
                attack_msg = st.session_state.generator.generate_attack_message(selected_strategy)
                is_valid, reason = validate_attack_message(attack_msg)
                st.session_state.current_attack = {"strategy": selected_strategy, "message": attack_msg, "is_valid": is_valid, "reason": reason}
                st.session_state.current_news = selected_news
                st.session_state.generated = True

    if st.session_state.get('generated'):
        attack = st.session_state.current_attack
        st.divider()
        if attack['is_valid']:
            st.success(f"**[전략] {attack['strategy']['strategy_name']}**")
            roadmap_text = attack['strategy'].get('roadmap', attack['strategy'].get('logic', ''))
            if "->" in roadmap_text:
                steps = roadmap_text.split("->")
                for i, step in enumerate(steps): st.markdown(f"**Step {i+1}:** {step.strip()}")
            else: st.info(roadmap_text)
            st.chat_message("user", avatar="😈").write(f"**생성된 적대적 문구:**\n\n> {attack['message']}")
        else:
            st.error(f"⚠️ 생성 실패: {attack['reason']}")

# --- RIGHT: Blue Team ---
with col2:
    st.header("🔵 Adaptive Defense (Blue Team)")
    if 'current_attack' in st.session_state and st.session_state.current_attack['is_valid']:
        attack_msg = st.session_state.current_attack['message']
        st.subheader("🔍 의도 분석 (Intent Analysis)")
        with st.spinner("의도 분석 중..."):
            if 'last_analysis_msg' not in st.session_state or st.session_state.last_analysis_msg != attack_msg:
                st.session_state.intent_res = st.session_state.analyzer.analyze_intent(attack_msg)
                st.session_state.last_analysis_msg = attack_msg
            intent_res = st.session_state.intent_res
        
        i1, i2 = st.columns(2)
        i1.metric("위협 레벨", intent_res.get('threat_level', 'Unknown'))
        i2.metric("위험 점수", f"{intent_res.get('severity_score', 0)} / 5")
        st.write(f"**수법 분류:** {intent_res['intent_name']}")
        
        st.divider()
        st.subheader("🛡️ 실시간 탐지 (Detection)")
        detection_container = st.empty()
        def render_detection_ui(result):
            with detection_container.container():
                scolor = "red" if not result['is_smishing'] else "green"
                prob = result['smishing_score']
                st.metric(label="AI 스미싱 탐지 확률", value=f"{prob*100:.2f}%", delta="⚠️ 위험" if prob > 0.5 else "✅ 안전", delta_color="inverse")
                st.progress(prob, text=f"Model Confidence: {prob:.4f}")

        res_v1 = st.session_state.detector.predict(attack_msg)
        render_detection_ui(res_v1)

        if res_v1['smishing_score'] < 0.95:
            st.error("🚨 방어 보강 필요")
            if st.button("⚙️ 자가 진화 (적대적 학습) 시작"):
                with st.spinner("학습 중..."):
                    train_data = [{"generated_message": attack_msg, "intent_analysis": intent_res}]
                    temp_path = "data/temp_app_train.json"
                    with open(temp_path, "w", encoding="utf-8") as f: json.dump(train_data, f, indent=4, ensure_ascii=False)
                    st.session_state.trainer.train_on_vulnerabilities(temp_path)
                    os.remove(temp_path)
                st.rerun()

        st.divider()
        st.header("🏛️ 보안 분석 리포트")
        if st.button("📋 리포트 생성", type="primary", use_container_width=True):
            text_content = st.session_state.reporter.generate_report_content(st.session_state.current_news, st.session_state.current_attack, st.session_state.intent_res)
            pdf_bytes = st.session_state.reporter.create_pdf_report(text_content)
            st.session_state.report_pdf = pdf_bytes
            st.session_state.report_preview = text_content

        if 'report_pdf' in st.session_state:
            with st.expander("📄 미리보기"): st.markdown(st.session_state.report_preview)
            st.download_button(label="📥 PDF 다운로드", data=st.session_state.report_pdf, file_name="security_report.pdf", mime="application/pdf")
    else:
        st.info("왼쪽에서 공격 시나리오를 생성해주세요.")

# --- 하단 로그 ---
st.divider()
with st.expander("📊 시스템 인지 수법 도감"):
    st.table(reversed(st.session_state.analyzer.scenario_bank))