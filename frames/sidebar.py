import datetime

import streamlit as st

from utils.schemas import AkshareParams, BacktraderParams


def akshare_selector_ui() -> AkshareParams:
    """akshare params

    :return: AkshareParams
    """
    st.sidebar.markdown("# Akshare Config")

    # 新增：市场选择下拉框
    market = st.sidebar.selectbox("市场", ("A股", "港股"), index=0)
    market_code = "a" if market == "A股" else "hk"

    # 根据市场显示不同的代码提示
    if market == "A股":
        symbol = st.sidebar.text_input("股票代码", placeholder="例如：600070")
    else:
        symbol = st.sidebar.text_input("股票代码", placeholder="例如：00700")

    period = st.sidebar.selectbox("周期", ("daily", "weekly", "monthly"))
    start_date = st.sidebar.date_input("开始日期", datetime.date(1970, 1, 1))
    start_date = start_date.strftime("%Y%m%d")
    end_date = st.sidebar.date_input("结束日期", datetime.datetime.today())
    end_date = end_date.strftime("%Y%m%d")

    # 港股不支持复权，根据市场类型显示不同选项
    if market == "A股":
        adjust = st.sidebar.selectbox("复权方式", ("qfq", "hfq", ""))
    else:
        adjust = st.sidebar.selectbox("复权方式", ("",), disabled=True)

    return AkshareParams(
        symbol=symbol,
        period=period,
        start_date=start_date,
        end_date=end_date,
        adjust=adjust,
        market=market_code  # 传递市场类型
    )


def backtrader_selector_ui() -> BacktraderParams:
    """backtrader params

    :return: BacktraderParams
    """
    st.sidebar.markdown("# BackTrader Config")
    start_date = st.sidebar.date_input("回测开始日期", datetime.date(2000, 1, 1))
    end_date = st.sidebar.date_input("回测结束日期", datetime.datetime.today())
    start_cash = st.sidebar.number_input("初始资金", min_value=0, value=100000, step=10000)
    commission_fee = st.sidebar.number_input("佣金比例", min_value=0.0, max_value=1.0, value=0.001, step=0.0001)
    stake = st.sidebar.number_input("每次交易股数", min_value=0, value=100, step=10)
    return BacktraderParams(
        start_date=start_date,
        end_date=end_date,
        start_cash=start_cash,
        commission_fee=commission_fee,
        stake=stake,
    )