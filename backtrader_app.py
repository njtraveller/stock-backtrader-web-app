import streamlit as st
from streamlit_echarts import st_pyecharts
import pandas as pd

from charts import draw_pro_kline, draw_result_bar
from frames import akshare_selector_ui, backtrader_selector_ui, params_selector_ui
from utils.load import load_strategy
from utils.logs import logger
from utils.processing import gen_stock_df, run_backtrader
from utils.schemas import StrategyBase
from utils.ai_analyzer import StockAIAnalyzer  # 导入AI分析器

st.set_page_config(page_title="backtrader", page_icon=":chart_with_upwards_trend:", layout="wide")


def generate_technical_summary(par_df: pd.DataFrame) -> str:
    """生成技术分析摘要"""
    logger.info("生成技术分析摘要")

    if par_df.empty:
        logger.warning("技术分析数据为空")
        return "暂无技术分析数据"

    # 找到表现最好的策略参数组合
    best_idx = par_df['return'].idxmax()
    best_params = par_df.loc[best_idx]

    summary = f"技术分析显示，最佳策略参数组合的回测结果为：\n"
    summary += f"- 回报率: {best_params['return']:.2f}%\n"
    summary += f"- 最大回撤: {best_params['dd']:.2f}%\n"
    summary += f"- 夏普比率: {best_params['sharpe']:.2f}\n"

    # 添加参数信息
    param_cols = [col for col in par_df.columns if col not in ['return', 'dd', 'sharpe']]
    summary += "最佳参数: " + ", ".join([f"{col}={best_params[col]}" for col in param_cols])

    logger.debug(f"生成的技术分析摘要: {summary}")
    return summary


def main():
    logger.info("应用启动")

    # 初始化AI分析器
    try:
        ai_analyzer = StockAIAnalyzer()
        logger.info("AI分析器初始化成功")
    except Exception as e:
        logger.error(f"AI分析器初始化失败: {str(e)}")
        st.error(f"AI分析功能初始化失败: {str(e)}")
        ai_analyzer = None

    ak_params = akshare_selector_ui()
    bt_params = backtrader_selector_ui()

    # 显示当前选择的市场
    market_name = "A股" if ak_params.market == "a" else "港股"
    st.sidebar.info(f"当前市场: {market_name}")
    logger.info(f"当前选择市场: {market_name}, 股票代码: {ak_params.symbol}")

    if ak_params.symbol:
        stock_df = gen_stock_df(ak_params)
        if stock_df.empty:
            st.error(f"获取{market_name}数据失败，请检查代码是否正确！")
            logger.error(f"获取{market_name}数据失败，代码: {ak_params.symbol}")
            return

        st.subheader(f"{market_name}K线图")
        kline = draw_pro_kline(stock_df)
        st_pyecharts(kline, height="500px")

        st.subheader("策略回测")
        name = st.selectbox("选择策略", list(strategy_dict.keys()))
        submitted, params = params_selector_ui(strategy_dict[name])

        # 存储技术分析结果用于AI分析
        technical_summary = ""
        par_df = None

        if submitted:
            logger.info(f"开始策略回测 - 策略: {name}, 参数: {params}")
            logger.info(f"akshare参数: {ak_params}")
            logger.info(f"backtrader参数: {bt_params}")

            # 数据列名映射，保持与回测引擎兼容
            stock_df = stock_df.rename(
                columns={
                    "日期": "date",
                    "开盘": "open",
                    "收盘": "close",
                    "最高": "high",
                    "最低": "low",
                    "成交量": "volume",
                }
            )

            try:
                strategy = StrategyBase(name=name, params=params)
                par_df = run_backtrader(stock_df, strategy, bt_params)
                logger.info(f"策略回测完成，结果数量: {len(par_df)}")

                st.dataframe(par_df.style.highlight_max(subset=par_df.columns[-3:]))
                bar = draw_result_bar(par_df)
                st_pyecharts(bar, height="500px")

                # 生成技术分析摘要
                technical_summary = generate_technical_summary(par_df)
                with st.expander("技术分析摘要"):
                    st.text(technical_summary)
            except Exception as e:
                logger.error(f"策略回测失败: {str(e)}")
                st.error(f"策略回测失败: {str(e)}")

        # AI分析部分
        st.subheader("AI增强分析")
        stock_name = st.text_input("股票名称（可选）", placeholder="输入股票名称可提高分析准确性")

        # 只有当获取了股票数据且AI分析器初始化成功后才显示AI分析按钮
        if not stock_df.empty and ai_analyzer is not None:
            if st.button("运行AI综合分析", disabled=not submitted):
                with st.spinner("正在获取新闻并进行AI分析..."):
                    logger.info(f"用户触发AI综合分析 - 股票代码: {ak_params.symbol}, 名称: {stock_name}")

                    # 调用AI分析器
                    result = ai_analyzer.integrate_analysis(
                        stock_code=ak_params.symbol,
                        technical_summary=technical_summary,
                        stock_name=stock_name
                    )

                    if result["success"]:
                        st.success(f"成功分析了{result['news_count']}条相关新闻")
                        logger.info(f"AI分析成功完成 - 处理新闻数量: {result['news_count']}")

                        with st.expander("新闻情感分析"):
                            st.write(result["news_analysis"])

                        with st.expander("综合投资分析报告"):
                            st.write(result["comprehensive_analysis"])
                    else:
                        st.error(f"分析失败: {result['message']}")
                        logger.error(f"AI分析失败: {result['message']}")
        elif ai_analyzer is None:
            st.warning("AI分析功能不可用，请检查配置")


strategy_dict = load_strategy("./config/strategy.yaml")

if __name__ == "__main__":
    main()