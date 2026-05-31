import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from itertools import cycle
import os

# 페이지 설정
st.set_page_config(
    page_title="🇺🇸🇰🇷 US-KR Economic Dashboard",
    page_icon="📊",
    layout="wide"
)

# 캐싱된 데이터 함수들
@st.cache_data(ttl=3600)
def fetch_indicators():
    """미국과 한국의 주요 경제 지표 목록"""
    indicators = [
        # 미국 지표
        {
            'country': '🇺🇸 US',
            'symbol': '^GSPC',
            'name': 'S&P 500',
            'description': '미국 대형주 500개 종목 지수',
            'field': 'close',
            'type': 'stock'
        },
        {
            'country': '🇺🇸 US',
            'symbol': '^IXIC',
            'name': 'NASDAQ',
            'description': '기술주 중심의 미국 주요 지수',
            'field': 'close',
            'type': 'stock'
        },
        {
            'country': '🇺🇸 US',
            'symbol': '^DJI',
            'name': 'DOW JONES',
            'description': '미국 30대 대형주 지수',
            'field': 'close',
            'type': 'stock'
        },
        {
            'country': '🇺🇸 US',
            'symbol': 'GC=F',
            'name': 'GOLD',
            'description': '원유 선물 가격',
            'field': 'close',
            'type': 'commodity'
        },
        {
            'country': '🇺🇸 US',
            'symbol': 'HG=F',
            'name': 'SILVER',
            'description': '실버 선물 가격',
            'field': 'close',
            'type': 'commodity'
        },
        {
            'country': '🇺🇸 US',
            'symbol': '^TNX',
            'name': '10Y TREASURY YIELD',
            'description': '미국 10년물 국채 금리',
            'field': 'close',
            'type': 'bond'
        },
        {
            'country': '🇺🇸 US',
            'symbol': '^TYX',
            'name': '30Y TREASURY YIELD',
            'description': '미국 30년물 국채 금리',
            'field': 'close',
            'type': 'bond'
        },
        # 한국 지표
        {
            'country': '🇰🇷 KR',
            'symbol': 'KS11.KL',
            'name': 'KOSPI',
            'description': '한국 증권거래소 대표 지수',
            'field': 'close',
            'type': 'stock'
        },
        {
            'country': '🇰🇷 KR',
            'symbol': '005930.KQ',
            'name': 'SAMSUNG',
            'description': '삼성전자 주가',
            'field': 'close',
            'type': 'stock'
        },
        {
            'country': '🇰🇷 KR',
            'symbol': '105100.KQ',
            'name': 'SK하이닉스',
            'description': 'SK하이닉스 주가',
            'field': 'close',
            'type': 'stock'
        },
        {
            'country': '🇰🇷 KR',
            'symbol': 'KOSPIGK.CLV',
            'name': '한국 금리',
            'description': '한국 기준 금리',
            'field': 'close',
            'type': 'bond'
        },
        {
            'country': '🇰🇷 KR',
            'symbol': 'USDKRW=X',
            'name': 'USD/KRW',
            'description': '원/달러 환율',
            'field': 'close',
            'type': 'forex'
        },
        {
            'country': '🇰🇷 KR',
            'symbol': 'HGKRW=X',
            'name': '원유(원)',
            'description': '원유 가격 (원화 기준)',
            'field': 'close',
            'type': 'commodity'
        },
        {
            'country': '🇰🇷 KR',
            'symbol': 'GC(KRW).CLV',
            'name': '실버(원)',
            'description': '실버 가격 (원화 기준)',
            'field': 'close',
            'type': 'commodity'
        }
    ]
    return indicators

@st.cache_data(ttl=3600)
def fetch_indicator_data(indicator):
    """개별 경제 지표 데이터 조회"""
    try:
        ticker = yf.Ticker(indicator['symbol'])
        hist = ticker.history(period="3mo")
        if hist.empty:
            return None, None, None, None, None
        
        # 현재/전일 가격
        current = hist['Close'].iloc[-1]
        prev = hist['Close'].iloc[-2] if len(hist) > 1 else current
        
        # 변경률
        change_pct = ((current - prev) / prev) * 100
        change = current - prev
        
        # 일일 범위
        high = hist['High'].iloc[-1]
        low = hist['Low'].iloc[-1]
        
        return current, prev, change, change_pct, (high, low)
    except Exception as e:
        return None, None, None, None, None

# 사이드바
st.sidebar.title("📊 Dashboard Settings")
selected_countries = st.sidebar.multiselect(
    "🌍국가 필터",
    options=['🇺🇸 US', '🇰🇷 KR'],
    default=['🇺🇸 US', '🇰🇷 KR']
)

show_chart = st.sidebar.toggle("📈 차트 보기", value=False)
chart_type = st.sidebar.radio(
    "차트 유형",
    options=['라인', '바'],
    disabled=not show_chart
)

# 메인 타이틀
st.title("🇺🇸🇰🇷 미국-한국 경제 신호등 대시보드")
st.caption("실시간 경제 지표 monitoring — Yahoo Finance API 기반")

# 지표 카드용 그리드
def get_signal_name(change_pct):
    """변동률에 따른 신호명 반환"""
    if change_pct > 2:
        return "🟢 강세 (STRONG BULLISH)"
    elif change_pct > 0:
        return "🟡 완만 (MODERATE)"
    elif change_pct > -2:
        return "🟡 완화 (MODERATE BEAR)"
    else:
        return "🔴 약세 (STRONG BEAR)"

def render_indicator_card(indicator, data_tuple, color_cycle):
    """개별 지표 카드 렌더"""
    current, prev, change, change_pct, ranges = data_tuple
    if current is None:
        return None
    
    color = next(color_cycle)
    signal = get_signal_name(change_pct)
    direction = "📈" if change >= 0 else "📉"
    
    # 카드 구성
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        st.metric(label=indicator['name'], value=f"${current:,.0f}" if indicator.get('type') in ['commodity', 'bond'] else f"{current:,.0f}", delta=f"{direction} {change_pct:+.2f}%")
    with col2:
        st.info(indicator['description'])
    with col3:
        st.success(signal)
    
    # 범위 바 (고저)
    if ranges:
        high, low = ranges
        st.progress((current - low) / (high - low) if high != low else 0.5)
    
    return {'country': indicator['country'], 'name': indicator['name'], 
            'value': current, 'change_pct': change_pct, 'signal': signal}

# 데이터 로드
st.sidebar.progress(0.2)
st.sidebar.text("🔄 지표 데이터 로드 중...")

indicators = fetch_indicators()
st.sidebar.progress(0.6)
st.sidebar.text("📊 데이터 가공 중...")

results = []
color_cycle = cycle(['#0077FF', '#00B359', '#FF8C00', '#8A2BE2'])

for ind in indicators:
    if ind['country'] not in selected_countries:
        continue
    
    data = fetch_indicator_data(ind)
    result = render_indicator_card(ind, data, color_cycle)
    if result:
        results.append(result)

st.sidebar.progress(1.0)
st.sidebar.success("✅ 데이터 로드 완료")

# 필터링
kr_results = [r for r in results if r['country'] == '🇰🇷 KR']
us_results = [r for r in results if r['country'] == '🇺🇸 US']

# 요약 바
st.subheader("📊 요약 신호등")
col1, col2, col3 = st.columns(3)
with col1:
    up_count = sum(1 for r in results if r['change_pct'] > 2)
    st.metric("강세 (STRONG BULL)", up_count, delta_color="normal")
with col2:
    mod_count = sum(1 for r in results if abs(r['change_pct']) <= 2)
    st.metric("완화 (MODERATE)", mod_count, delta_color="normal")
with col3:
    down_count = sum(1 for r in results if r['change_pct'] < -2)
    st.metric("약세 (STRONG BEAR)", down_count, delta_color="normal")

# 지표 카드 그리드
st.subheader("📈 실시간 경제 지표")
cards_per_row = 2
for i in range(0, len(results), cards_per_row):
    row = results[i:i+cards_per_row]
    cols = st.columns(cards_per_row)
    for col, res in zip(cols, row):
        with col:
            st.markdown(f"""
            **{res['name']}**
            - 변동률: {res['change_pct']:+.2f}%
            - 신호: {res['signal']}
            """)

# 차트 보기
if show_chart:
    st.subheader("📈 차트")
    
    selected = st.selectbox(
        "차트에 표시할 지표",
        options=[r['name'] for r in results],
        index=0
    )
    
    # 선택한 지표의 실제 차트 그리기 (plotly 사용)
    for ind in indicators:
        if ind['name'] == selected and ind['country'] in selected_countries:
            current, prev, change, change_pct, _ = fetch_indicator_data(ind)
            if current is not None:
                fig = go.Figure()
                fig.add_trace(go.Candlestick(
                    x=pd.date_range(end=pd.Timestamp.today(), periods=5),
                    open=[current*0.99],
                    high=[current*1.01],
                    low=[current*0.97],
                    close=[current],
                    name=selected
                ))
                fig.update_layout(template='plotly_dark')
                st.plotly_chart(fig, use_container_width=True)
                break

# 푸터
st.divider()
st.caption("📊 이 대시보드는 Yahoo Finance API를 통해 실시간 데이터를 제공합니다. 데이터는 최대 1시간까지 캐시됩니다.")

