import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import math

# ==============================================================================
# 0. 데이터 정규화 및 가이드 텍스트 (NORMALIZATION & GUIDES)
# ==============================================================================

def normalize_financial_statements(income_df, balance_df):
    """
    재무제표의 항목 이름을 표준화합니다. 
    API마다, 기업마다 다른 이름으로 제공되는 항목들을 하나의 표준 이름으로 통일합니다.
    """
    # 순이익(Net Income)에 대한 잠재적 이름 목록 (우선순위 순)
    NET_INCOME_KEYS = [
        'Net Income Applicable To Common Stockholders',
        'Net Income Common Stockholders',
        'Diluted NI Availto Com Stockholders',
        'Net Income'
    ]
    # 희석 주식 수(Diluted Shares)에 대한 잠재적 이름 목록
    SHARES_KEYS = [
        'Diluted Average Shares',
        'Basic Average Shares'
    ]
    
    # 표준화된 이름 정의
    STANDARDIZED_NET_INCOME = 'Standardized Net Income'
    STANDARDIZED_SHARES = 'Standardized Average Shares'

    # --- 순이익 이름 정규화 ---
    found_key = None
    for key in NET_INCOME_KEYS:
        if key in income_df.index:
            found_key = key
            break
    if found_key:
        income_df = income_df.rename(index={found_key: STANDARDIZED_NET_INCOME})

    # --- 주식 수 이름 정규화 ---
    found_key = None
    for key in SHARES_KEYS:
        if key in income_df.index:
            found_key = key
            break
    if found_key:
        income_df = income_df.rename(index={found_key: STANDARDIZED_SHARES})
        
    return income_df, balance_df


# (해석 가이드 텍스트 함수들은 이전과 동일하게 유지됩니다)
SECTOR_AVERAGES = {
    'Technology': {'ROE': '약 20%', 'PER': '25~30', 'PBR': '3~5', 'PSR': '5~10', 'RevenueGrowth': '15%', 'OpMargin': '20%', 'NetMargin': '15%', 'DebtRatio': '0.5 이하', 'CurrentRatio': '2 이상'},
    'Financial Services': {'ROE': '약 10-12%', 'PER': '10~15', 'PBR': '1~2', 'PSR': 'N/A', 'RevenueGrowth': '5%', 'OpMargin': 'N/A', 'NetMargin': '10%', 'DebtRatio': '2~3 (특수성 감안)', 'CurrentRatio': 'N/A'},
    'Healthcare': {'ROE': '약 15%', 'PER': '20~25', 'PBR': '2~4', 'PSR': '3~5', 'RevenueGrowth': '10%', 'OpMargin': '15%', 'NetMargin': '10%', 'DebtRatio': '0.6 이하', 'CurrentRatio': '1.8 이상'},
    'Consumer Cyclical': {'ROE': '약 12%', 'PER': '15~20', 'PBR': '2~3', 'PSR': '1~2', 'RevenueGrowth': '5%', 'OpMargin': '10%', 'NetMargin': '5%', 'DebtRatio': '1 내외', 'CurrentRatio': '1.5 이상'},
    'Industrials': {'ROE': '약 10%', 'PER': '15~20', 'PBR': '1.5~2.5', 'PSR': '1 내외', 'RevenueGrowth': '5-7%', 'OpMargin': '8%', 'NetMargin': '5%', 'DebtRatio': '1.2 이하', 'CurrentRatio': '1.5 이상'},
    'Default': {'ROE': '10-15%', 'PER': '15-20', 'PBR': '1-2', 'PSR': '1-2', 'RevenueGrowth': '5-10%', 'OpMargin': '10%', 'NetMargin': '5-10%', 'DebtRatio': '1 이하', 'CurrentRatio': '1.5 이상'}
}

def get_guide_text(metric, sector=""):
    sector_key = sector if sector in SECTOR_AVERAGES else 'Default'
    averages = SECTOR_AVERAGES[sector_key]
    diluted_text = "(희석 주식 수 기준)"
    texts = {
        'Price': "주가는 시장이 평가하는 기업의 가치입니다. 꾸준히 오르면 좋지만, 급등은 과열 신호일 수 있어요. 지난 1년 최고/최저가나 200일 이동평균선과 비교해보세요.",
        'ROE': f"자기자본으로 얼마나 효율적으로 이익을 내는지 보여줘요. 보통 15% 이상이면 훌륭합니다. 업계 평균(예: 기술주 {averages['ROE']})보다 높고 부채비율이 낮으면 강력한 기업 신호예요.",
        'EPS': f"주당순이익{diluted_text}으로, 주주 몫이 얼마나 성장하는지 보여줍니다. 매년 10% 이상 꾸준히 성장하면 긍정적! 과거 EPS 성장률이나 경쟁사와 비교해보세요.",
        'Revenue': f"기업의 사업 규모와 성장성을 보여주는 매출입니다. 매년 10% 이상 성장하면 건강한 기업! 산업별 기준(예: 기술주 {averages['RevenueGrowth']})과 비교하여 성장성을 판단하세요.",
        'OperatingIncome': f"매출에서 원가와 비용을 뺀 핵심 영업이익입니다. 기업의 주력 사업이 얼마나 효율적인지 보여주죠. 꾸준히 증가하고, 업계 평균(예: 기술주 {averages['OpMargin']})보다 높은 이익률을 보이는지 확인하세요.",
        'NetIncome': f"세금까지 모두 떼고 남은 최종 순이익{diluted_text}입니다. 안정적으로 늘어나는 것이 중요해요. 업계 평균 순이익률(예: 기술주 {averages['NetMargin']})과 비교해보세요.",
        'OperatingMargin': f"영업이익률은 비용 관리 능력을 보여줍니다. 10% 이상이면 안정적이며, 높을수록 좋아요. 업계 평균(예: 기술주 {averages['OpMargin']})과 비교하여 기업의 수익성을 평가하세요.",
        'NetMargin': f"순이익률{diluted_text}은 기업의 최종적인 수익 창출 능력을 나타냅니다. 10% 이상이면 훌륭해요! 업계 평균(예: 기술주 {averages['NetMargin']})보다 높고 꾸준히 상승하는지 보세요.",
        'DebtToEquity': f"부채비율은 재무 안정성을 나타냅니다. 보통 1(100%) 미만이면 안정적, 2를 초과하면 위험 신호일 수 있어요. 산업 특성(예: 금융업은 높음, 기술주 {averages['DebtRatio']})을 감안하여 비교하세요.",
        'CurrentRatio': f"유동비율은 1년 내에 갚아야 할 빚을 얼마나 감당할 수 있는지 보여줍니다. 1.5~2 이상이 이상적이에요. 업계 평균(예: 기술주 {averages['CurrentRatio']})과 비교하여 단기 안정성을 체크하세요.",
        'PER': f"주가수익비율{diluted_text}은 현재 주가가 이익 대비 얼마나 높은지 보여줍니다. 시장의 기대감을 나타내죠. 업계 평균(예: 기술주 {averages['PER']})이나 S&P 500 평균(약 20)과 비교해보세요.",
        'PBR': f"주가순자산비율{diluted_text}은 주가가 기업의 순자산 대비 몇 배인지를 보여줍니다. 1 미만이면 저평가 가능성이 있어요. 업계 평균(예: 기술주 {averages['PBR']})과 ROE를 함께 보면 더 정확해요.",
        'PSR': f"주가매출비율{diluted_text}은 주가가 매출액 대비 얼마나 높은지를 나타냅니다. 특히 신생 성장주 평가에 유용해요. 2 미만이면 매력적일 수 있으며, 업계(예: 기술주 {averages['PSR']})와 비교하세요."
    }
    return texts.get(metric, "")

def draw_styled_caption(text):
    st.markdown(f"<div style='font-size: 12px; color: #9A9A9A; text-align: left; margin-top: -10px; margin-bottom: 10px;'>{text}</div>", unsafe_allow_html=True)

# ==============================================================================
# 1. 페이지 설정 (PAGE CONFIG)
# ==============================================================================
def setup_page():
    st.set_page_config(page_title="Invest Deck", page_icon="📊", layout="wide")
    st.title("📊 Invest Deck")

# ==============================================================================
# 2. 데이터 관리 (DATA HANDLING)
# ==============================================================================
@st.cache_data(ttl=3600)
def get_stock_info(ticker):
    try:
        info = yf.Ticker(ticker).info
        if not info or 'symbol' not in info: return None
        return info
    except Exception: return None

@st.cache_data(ttl=3600)
def get_ohlc_data(ticker, interval_rule):
    if interval_rule.get('resample', False):
        base_hist = yf.Ticker(ticker).history(period="max", interval=interval_rule['base_interval'])
        if base_hist.empty: return base_hist
        ohlc_logic = {'Open': 'first', 'High': 'max', 'Low': 'min', 'Close': 'last', 'Volume': 'sum'}
        resampled_hist = base_hist.resample(interval_rule['rule']).apply(ohlc_logic)
        resampled_hist.dropna(inplace=True)
        return resampled_hist
    else:
        return yf.Ticker(ticker).history(period="max", interval=interval_rule['interval'])

# --- 데이터 정규화 로직이 추가된 함수 ---
@st.cache_data(ttl=3600)
def get_financial_statements(ticker):
    stock = yf.Ticker(ticker)
    
    # 원본 데이터 로드
    annual_income_raw, annual_balance_raw = stock.financials, stock.balance_sheet
    quarterly_income_raw, quarterly_balance_raw = stock.quarterly_financials, stock.quarterly_balance_sheet
    
    # 정규화 함수 적용
    annual_income, annual_balance = normalize_financial_statements(annual_income_raw, annual_balance_raw)
    quarterly_income, quarterly_balance = normalize_financial_statements(quarterly_income_raw, quarterly_balance_raw)

    statements = {
        'annual_income': annual_income, 'annual_balance': annual_balance, 'annual_cashflow': stock.cashflow,
        'quarterly_income': quarterly_income, 'quarterly_balance': quarterly_balance, 'quarterly_cashflow': stock.quarterly_cashflow,
    }
    return statements

# --- 표준화된 키를 사용하도록 수정된 함수 ---
@st.cache_data(ttl=3600)
def calculate_key_metrics(statements, period_prefix):
    income = statements[f'{period_prefix}_income']
    balance = statements[f'{period_prefix}_balance']
    if income.empty or balance.empty: return pd.DataFrame()
    metrics_dict = {}
    def safe_divide(numerator, denominator): return (numerator / denominator.where(denominator != 0)).fillna(0)
    
    # 표준화된 키 사용
    if 'Standardized Net Income' in income.index and 'Standardized Average Shares' in income.index:
        metrics_dict['EPS'] = safe_divide(income.loc['Standardized Net Income'], income.loc['Standardized Average Shares'])
    
    if 'Standardized Net Income' in income.index and 'Stockholders Equity' in balance.index:
        metrics_dict['ROE'] = safe_divide(income.loc['Standardized Net Income'], balance.loc['Stockholders Equity'])
        
    if 'Operating Income' in income.index and 'Total Revenue' in income.index:
        metrics_dict['Operating Margin'] = safe_divide(income.loc['Operating Income'], income.loc['Total Revenue'])
        
    if 'Standardized Net Income' in income.index and 'Total Revenue' in income.index:
        metrics_dict['Net Margin'] = safe_divide(income.loc['Standardized Net Income'], income.loc['Total Revenue'])
        
    if 'Total Liabilities Net Minority Interest' in balance.index and 'Stockholders Equity' in balance.index:
        metrics_dict['Debt to Equity'] = safe_divide(balance.loc['Total Liabilities Net Minority Interest'], balance.loc['Stockholders Equity'])
        
    if 'Current Assets' in balance.index and 'Current Liabilities' in balance.index:
        metrics_dict['Current Ratio'] = safe_divide(balance.loc['Current Assets'], balance.loc['Current Liabilities'])
        
    if not metrics_dict: return pd.DataFrame()
    return pd.DataFrame(metrics_dict).transpose().dropna(axis=1, how='all')

# --- 표준화된 키를 사용하도록 수정된 함수 ---
@st.cache_data(ttl=3600)
def get_historical_valuation(ticker, period_prefix):
    try:
        statements = get_financial_statements(ticker) # 정규화된 데이터 사용
        income = statements[f'{period_prefix}_income']
        balance = statements[f'{period_prefix}_balance']
        
        required_income_keys = ['Standardized Net Income', 'Standardized Average Shares', 'Total Revenue']
        required_balance_keys = ['Stockholders Equity']
        if not all(k in income.index for k in required_income_keys) or not all(k in balance.index for k in required_balance_keys):
            return pd.DataFrame()

        income_sorted = income.sort_index(axis=1)
        balance_sorted = balance.sort_index(axis=1)
        common_dates = income_sorted.columns.intersection(balance_sorted.columns)
        if common_dates.empty: return pd.DataFrame()

        net_income = income_sorted.loc['Standardized Net Income', common_dates]
        shares = income_sorted.loc['Standardized Average Shares', common_dates]
        equity = balance_sorted.loc['Stockholders Equity', common_dates]
        revenue = income_sorted.loc['Total Revenue', common_dates]

        eps_series = net_income / shares
        bps_series = equity / shares
        sps_series = revenue / shares

        hist_prices = yf.Ticker(ticker).history(period="max")['Close']
        hist_prices.index = pd.to_datetime(hist_prices.index).tz_localize(None)
        
        valuation_df = pd.DataFrame({'EPS': eps_series, 'BPS': bps_series, 'SPS': sps_series})
        valuation_df.index = pd.to_datetime(valuation_df.index)
        
        prices_at_date = hist_prices.reindex(valuation_df.index, method='nearest', tolerance=pd.Timedelta('30D'))
        valuation_df['Price'] = prices_at_date
        
        valuation_df['PER'] = (valuation_df['Price'] / valuation_df['EPS'].where(valuation_df['EPS'] > 0)).fillna(0)
        valuation_df['PBR'] = (valuation_df['Price'] / valuation_df['BPS'].where(valuation_df['BPS'] != 0)).fillna(0)
        valuation_df['PSR'] = (valuation_df['Price'] / valuation_df['SPS'].where(valuation_df['SPS'] != 0)).fillna(0)
        
        return valuation_df.dropna()
    except Exception:
        return pd.DataFrame()

# ==============================================================================
# 3. UI 컴포넌트 (UI COMPONENTS) - (이하 코드는 표준 키를 사용하도록 일부 수정)
# ==============================================================================
def draw_sidebar():
    st.sidebar.header("Search")
    with st.sidebar.form(key='search_form'):
        col1, col2 = st.columns([3, 1])
        with col1: ticker_input = st.text_input("Enter stock ticker", placeholder="e.g., AAPL", label_visibility="collapsed")
        with col2: search_button = st.form_submit_button(label="🔍")
    if search_button and ticker_input: st.session_state.ticker = ticker_input.upper()

def draw_chart_tab(info):
    st.markdown(f"""
    <div style="line-height: 1.2;">
        <h2 style="margin-bottom: 0; margin-top: 0;">{info.get('symbol', 'N/A')}</h2>
        <p style="font-size: 16px; color: grey; margin-top: 0;">{info.get('longName', 'N/A')} | {info.get('exchange', 'N/A')}</p>
    </div>
    """, unsafe_allow_html=True)
    
    interval_options = { "Daily": {'interval': '1d', 'resample': False}, "Weekly": {'interval': '1wk', 'resample': False}, "Monthly": {'interval': '1mo', 'resample': False}, "Quarterly": {'interval': '3mo', 'resample': False}, "Biannually": {'base_interval': '1mo', 'rule': '6M', 'resample': True}, "Yearly": {'base_interval': '1mo', 'rule': 'A', 'resample': True} }
    
    selected_interval_label = st.selectbox(
        label="Select Interval",
        options=list(interval_options.keys()), 
        index=0, 
        label_visibility="collapsed"
    )
    
    interval_rule = interval_options[selected_interval_label]
    hist = get_ohlc_data(info['symbol'], interval_rule)
    if hist.empty: st.warning("주가 기록을 가져올 수 없습니다."); return
    
    fig = go.Figure(data=[go.Scatter(x=hist.index, y=hist['Close'], mode='lines', name='종가', line=dict(color='#1f77b4'))])

    all_years = hist.index.year.unique() # 데이터에 있는 모든 연도를 가져옴

    tickvals = [] # 틱을 표시할 날짜 위치
    ticktext = [] # 틱에 표시될 연도 텍스트

    # 각 연도별로 반복
    for year in all_years:
        # 해당 연도의 가장 첫 번째 데이터 날짜를 찾음
        first_date_of_year = hist[hist.index.year == year].index.min()

        tickvals.append(first_date_of_year) # 틱 위치로 추가
        ticktext.append(str(year))          # 틱 텍스트로 추가

    # 위에서 계산된 위치와 텍스트로 x축을 설정
    fig.update_xaxes(type='category', tickmode='array', tickvals=tickvals, ticktext=ticktext) 
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(title_text=None, xaxis_title=None, yaxis_title='Price (USD)', xaxis_rangeslider_visible=False, template='plotly_dark', dragmode='pan', margin=dict(l=20, r=20, t=40, b=20))
    config = {'scrollZoom': True, 'modeBarButtonsToRemove': ['zoom2d', 'pan2d', 'select2d', 'lasso2d', 'autoScale2d']}
    st.plotly_chart(fig, use_container_width=True, config=config)
    draw_styled_caption(get_guide_text('Price'))

def draw_info_tab(info):
    st.subheader(f"[{info['symbol']}] {info['longName']}")
    st.write(info['longBusinessSummary']); st.divider()
    st.write(f"**Sector:** {info.get('sector', 'N/A')}"); st.write(f"**Industry:** {info.get('industry', 'N/A')}"); st.write(f"**Website:** {info.get('website', 'N/A')}")

def draw_income_statement_chart(income_statement, period, info):
    df_sorted = income_statement.sort_index(axis=1, ascending=True)
    # 표준화된 키 사용
    required_indices = ['Total Revenue', 'Operating Income', 'Standardized Net Income']
    df_cleaned = df_sorted.dropna(axis=1, how='all', subset=required_indices)
    if df_cleaned.empty or not all(k in df_cleaned.index for k in required_indices): return
    x_labels = [col.strftime('%Y') for col in df_cleaned.columns] if period == "Annual" else [pd.Period(ts, freq='Q').strftime('%Y Q%q') for ts in df_cleaned.columns]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=x_labels, y=df_cleaned.loc['Total Revenue'], name='Revenue', marker_color='#D3D3D3', opacity=0.6))
    fig.add_trace(go.Scatter(x=x_labels, y=df_cleaned.loc['Operating Income'], mode='lines+markers', name='Operating Income', line=dict(color='#1f77b4', width=3)))
    fig.add_trace(go.Scatter(x=x_labels, y=df_cleaned.loc['Standardized Net Income'], mode='lines+markers', name='Net Income (Diluted)', line=dict(color='#d62728', width=3)))
    fig.update_layout(title_text='Profitability Trend', template='plotly_dark', height=450, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    fig.update_xaxes(type='category'); st.plotly_chart(fig, use_container_width=True)
    sector = info.get('sector', '')
    draw_styled_caption(get_guide_text('Revenue', sector))
    draw_styled_caption(get_guide_text('OperatingIncome', sector))
    draw_styled_caption(get_guide_text('NetIncome', sector))

def draw_profitability_margins_chart(metrics_df, period, info):
    # (이 함수는 metrics_df를 사용하므로 직접적인 변경은 필요 없음)
    df_sorted = metrics_df.sort_index(axis=1, ascending=True)
    df_cleaned = df_sorted.dropna(axis=1, how='all', subset=['Operating Margin', 'Net Margin'])
    if df_cleaned.empty: return
    x_labels = [col.strftime('%Y') for col in df_cleaned.columns] if period == "Annual" else [pd.Period(ts, freq='Q').strftime('%Y Q%q') for ts in df_cleaned.columns]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x_labels, y=df_cleaned.loc['Operating Margin'], mode='lines+markers', name='Operating Margin', line=dict(color='#1f77b4', width=3)))
    fig.add_trace(go.Scatter(x=x_labels, y=df_cleaned.loc['Net Margin'], mode='lines+markers', name='Net Margin', line=dict(color='#d62728', width=3)))
    fig.update_layout(title_text='Profitability Ratio Trend', template='plotly_dark', height=450, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    fig.update_xaxes(type='category'); fig.update_yaxes(tickformat=".2%"); st.plotly_chart(fig, use_container_width=True)
    sector = info.get('sector', '')
    draw_styled_caption(get_guide_text('OperatingMargin', sector))
    draw_styled_caption(get_guide_text('NetMargin', sector))

def draw_stability_ratio_chart(metrics_df, period, info):
    df_sorted = metrics_df.sort_index(axis=1, ascending=True)
    df_cleaned = df_sorted.dropna(axis=1, how='all', subset=['Debt to Equity', 'Current Ratio'])
    if df_cleaned.empty: return
    x_labels = [col.strftime('%Y') for col in df_cleaned.columns] if period == "Annual" else [pd.Period(ts, freq='Q').strftime('%Y Q%q') for ts in df_cleaned.columns]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x_labels, y=df_cleaned.loc['Debt to Equity'], mode='lines+markers', name='Debt to Equity', line=dict(color='#ff7f0e', width=3)))
    fig.add_trace(go.Scatter(x=x_labels, y=df_cleaned.loc['Current Ratio'], mode='lines+markers', name='Current Ratio', line=dict(color='#2ca02c', width=3)))
    fig.update_layout(title_text='Stability Ratio Trend', template='plotly_dark', height=450, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    fig.update_xaxes(type='category'); fig.update_yaxes(tickformat=".0%"); st.plotly_chart(fig, use_container_width=True)
    sector = info.get('sector', '')
    draw_styled_caption(get_guide_text('DebtToEquity', sector))
    draw_styled_caption(get_guide_text('CurrentRatio', sector))

def draw_roe_chart(metrics_df, period, info):
    df_sorted = metrics_df.sort_index(axis=1, ascending=True)
    df_cleaned = df_sorted.dropna(axis=1, how='all', subset=['ROE'])
    if df_cleaned.empty: return
    x_labels = [col.strftime('%Y') for col in df_cleaned.columns] if period == "Annual" else [pd.Period(ts, freq='Q').strftime('%Y Q%q') for ts in df_cleaned.columns]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x_labels, y=df_cleaned.loc['ROE'], mode='lines+markers', name='ROE', line=dict(color='#9467bd', width=3)))
    fig.update_layout(title_text='ROE (Return on Equity) Trend', template='plotly_dark', height=400); fig.update_yaxes(tickformat=".1%"); st.plotly_chart(fig, use_container_width=True)
    draw_styled_caption(get_guide_text('ROE', info.get('sector', '')))

def draw_eps_chart(metrics_df, period, info):
    df_sorted = metrics_df.sort_index(axis=1, ascending=True)
    df_cleaned = df_sorted.dropna(axis=1, how='all', subset=['EPS'])
    if df_cleaned.empty: return
    x_labels = [col.strftime('%Y') for col in df_cleaned.columns] if period == "Annual" else [pd.Period(ts, freq='Q').strftime('%Y Q%q') for ts in df_cleaned.columns]
    fig = go.Figure(); fig.add_trace(go.Scatter(x=x_labels, y=df_cleaned.loc['EPS'], mode='lines+markers', name='EPS', line=dict(color='#8c564b', width=3)))
    fig.update_layout(title_text='EPS (Earnings Per Share) Trend', template='plotly_dark', height=400); st.plotly_chart(fig, use_container_width=True)
    draw_styled_caption(get_guide_text('EPS', info.get('sector', '')))

def draw_single_valuation_chart(df, x_labels, metric_name, color, info):
    if metric_name not in df.columns or df[metric_name].empty:
        st.caption(f"Cannot display {metric_name} data.")
        return
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x_labels, y=df[metric_name], name=metric_name, mode='lines+markers', line=dict(color=color, width=3)))
    fig.update_layout(title_text=f'Historical {metric_name} Trend', template='plotly_dark', height=400, yaxis=dict(title=metric_name))
    fig.update_xaxes(type='category')
    st.plotly_chart(fig, use_container_width=True)
    draw_styled_caption(get_guide_text(metric_name, info.get('sector', '')))

def draw_valuation_tab(info, ticker, period, period_prefix):
    st.subheader("Current Valuation Metrics")
    cols = st.columns(3)
    cols[0].metric("PER (TTM)", f"{info.get('trailingPE', 'N/A'):.2f}" if info.get('trailingPE') else "N/A")
    cols[1].metric("PBR (MRQ)", f"{info.get('priceToBook', 'N/A'):.2f}" if info.get('priceToBook') else "N/A")
    cols[2].metric("PSR (TTM)", f"{info.get('priceToSalesTrailing12Months', 'N/A'):.2f}" if info.get('priceToSalesTrailing12Months') else "N/A")
    st.divider()
    st.subheader("Historical Valuation Trend")
    valuation_df = get_historical_valuation(ticker, period_prefix)
    if valuation_df.empty:
        st.warning("Could not calculate historical valuation. (Required data missing)")
    else:
        df_chrono = valuation_df.sort_index(ascending=True)
        x_labels = [d.strftime('%Y') for d in df_chrono.index] if period == "Annual" else [pd.Period(ts, freq='Q').strftime('%Y Q%q') for ts in df_chrono.index]
        draw_single_valuation_chart(df_chrono, x_labels, 'PER', '#1f77b4', info)
        draw_single_valuation_chart(df_chrono, x_labels, 'PBR', '#ff7f0e', info)
        draw_single_valuation_chart(df_chrono, x_labels, 'PSR', '#2ca02c', info)

def draw_key_financials_tab(ticker, statements, period, period_prefix, info):
    metrics_df = calculate_key_metrics(statements, period_prefix)
    st.markdown("#### Profitability")
    col1, col2 = st.columns(2)
    with col1:
        if 'ROE' in metrics_df.index: draw_roe_chart(metrics_df, period, info)
        else: st.caption("Cannot calculate ROE data.")
    with col2:
        if 'EPS' in metrics_df.index: draw_eps_chart(metrics_df, period, info)
        else: st.caption("Cannot calculate EPS data.")
    st.divider()
    income_statement = statements[f'{period_prefix}_income']
    if 'Standardized Net Income' in income_statement.index: draw_income_statement_chart(income_statement, period, info)
    else: st.warning(f"Cannot visualize profitability data for {ticker}.")
    st.divider()
    if all(k in metrics_df.index for k in ['Operating Margin', 'Net Margin']): draw_profitability_margins_chart(metrics_df, period, info)
    else: st.warning(f"Cannot visualize margin data for {ticker}.")
    st.divider()
    st.markdown("#### Stability")
    if all(k in metrics_df.index for k in ['Debt to Equity', 'Current Ratio']): draw_stability_ratio_chart(metrics_df, period, info)
    else: st.warning(f"Cannot visualize stability data for {ticker}.")
    with st.expander("View Original Financial Statements"):
        STATEMENT_MAP = { "Income Statement": "income", "Balance Sheet": "balance", "Cash Flow": "cashflow" }
        statement_type_korean = st.selectbox("Select Statement", list(STATEMENT_MAP.keys()))
        statement_type_english = STATEMENT_MAP[statement_type_korean]
        df_key = f"{period_prefix}_{statement_type_english}"; df = statements[df_key]
        if df.empty: st.warning(f"Could not retrieve {period} {statement_type_korean} data for {ticker}.")
        else: st.dataframe(df.style.format("{:,.0f}")); st.caption("All numbers in thousands of USD")

# ==============================================================================
# 4. 메인 실행 함수 (MAIN FUNCTION)
# ==============================================================================
def main():
    setup_page()
    draw_sidebar()
    if 'ticker' in st.session_state and st.session_state.ticker:
        current_ticker = st.session_state.ticker
        info = get_stock_info(current_ticker)
        if info is None:
            st.error(f"Could not find data for '{current_ticker}'."); del st.session_state.ticker
        else:
            tabs = st.tabs(["📈 Price", "🏢 Info", "💰 Financials", "⚖️ Valuation"])
            with tabs[0]: draw_chart_tab(info)
            with tabs[1]: draw_info_tab(info)
            
            statements = get_financial_statements(current_ticker)
            
            with tabs[2]:
                st.subheader(f"[{current_ticker}] Key Financials")
                period = st.radio("Select Period", ["Annual", "Quarterly"], horizontal=True, key="kf_period")
                period_prefix = 'annual' if period == "Annual" else 'quarterly'
                draw_key_financials_tab(current_ticker, statements, period, period_prefix, info)

            with tabs[3]:
                st.subheader(f"[{current_ticker}] Valuation")
                period_val = st.radio("Select Period", ["Annual", "Quarterly"], horizontal=True, key="val_period")
                period_prefix_val = 'annual' if period_val == "Annual" else 'quarterly'
                draw_valuation_tab(info, current_ticker, period_val, period_prefix_val)
    else:
        st.info("Please search for a stock ticker in the sidebar.")

if __name__ == "__main__":
    main()

