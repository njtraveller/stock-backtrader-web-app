import os
import json
import requests
from dotenv import load_dotenv
from typing import List, Dict, Optional

# 加载环境变量
load_dotenv()


class StockAIAnalyzer:
    def __init__(self):
        self.api_provider = os.getenv("API_PROVIDER", "ollama")
        self.openai_api_url = os.getenv("OPENAI_API_URL")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.news_model = os.getenv("NEWS_MODEL", "llama3.2:3b")
        self.tavily_api_key = os.getenv("TAVILY_API_KEY")

        # 初始化请求头
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.openai_api_key}"
        }

    def search_news(self, stock_code: str, stock_name: Optional[str] = None, limit: int = 10) -> List[Dict]:
        """使用TAVILY搜索股票相关新闻"""
        if not self.tavily_api_key:
            raise ValueError("TAVILY_API_KEY未配置")

        query = f"{stock_code} {stock_name} 股票 新闻 最新" if stock_name else f"{stock_code} 股票 新闻 最新"

        response = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": self.tavily_api_key,
                "query": query,
                "limit": limit,
                "include_summary": True,
                "include_images": False,
                "search_depth": "medium"
            }
        )

        if response.status_code == 200:
            result = response.json()
            return result.get("results", [])
        else:
            raise Exception(f"搜索失败: {response.text}")

    def analyze_news_sentiment(self, news_articles: List[Dict]) -> Dict:
        """分析新闻情感和关键信息"""
        if not self.openai_api_url or not self.openai_api_key:
            raise ValueError("OpenAI API配置不完整")

        # 提取新闻内容
        news_content = "\n\n".join([
            f"标题: {article.get('title')}\n摘要: {article.get('summary')}\n来源: {article.get('url')}"
            for article in news_articles
        ])

        prompt = f"""
        请分析以下关于特定股票的新闻内容，提供:
        1. 整体市场情绪（正面/负面/中性）
        2. 3个最关键的影响因素
        3. 对股票短期（1周）和中期（1个月）走势的可能影响
        4. 主要风险点

        新闻内容:
        {news_content}
        """

        data = {
            "model": self.news_model,
            "messages": [
                {"role": "system", "content": "你是一位资深金融分析师，擅长分析新闻对股票的影响。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3
        }

        response = requests.post(
            f"{self.openai_api_url}/chat/completions",
            headers=self.headers,
            json=data
        )

        if response.status_code == 200:
            result = response.json()
            return {
                "analysis": result["choices"][0]["message"]["content"],
                "news_count": len(news_articles)
            }
        else:
            raise Exception(f"AI分析失败: {response.text}")

    def integrate_analysis(self, stock_code: str, technical_summary: str, stock_name: Optional[str] = None) -> Dict:
        """整合技术分析和新闻分析，提供综合报告"""
        try:
            # 1. 获取新闻
            news = self.search_news(stock_code, stock_name)
            if not news:
                return {
                    "success": False,
                    "message": "未找到相关新闻",
                    "analysis": ""
                }

            # 2. 分析新闻情感
            news_analysis = self.analyze_news_sentiment(news)

            # 3. 综合分析
            prompt = f"""
            基于以下技术分析和新闻分析，提供一份综合的股票分析报告:

            技术分析摘要:
            {technical_summary}

            新闻分析:
            {news_analysis['analysis']}

            请提供:
            1. 综合评价（买入/持有/卖出）
            2. 支持该评价的关键理由
            3. 潜在风险提示
            4. 投资建议
            """

            data = {
                "model": self.news_model,
                "messages": [
                    {"role": "system", "content": "你是一位资深股票分析师，能够综合技术面和基本面因素提供投资建议。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.4
            }

            response = requests.post(
                f"{self.openai_api_url}/chat/completions",
                headers=self.headers,
                json=data
            )

            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "news_count": len(news),
                    "news_analysis": news_analysis["analysis"],
                    "comprehensive_analysis": result["choices"][0]["message"]["content"]
                }
            else:
                return {
                    "success": False,
                    "message": f"综合分析失败: {response.text}",
                    "analysis": ""
                }

        except Exception as e:
            return {
                "success": False,
                "message": str(e),
                "analysis": ""
            }