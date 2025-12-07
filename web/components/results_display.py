"""
分析结果显示组件
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from datetime import datetime

# 导入导出功能
from utils.report_exporter import render_export_buttons

# 导入日志模块
from tradingagents.utils.logging_manager import get_logger
logger = get_logger('web')

# 导入翻译工具
from web.utils.translator import t, get_translator

def render_results(results):
    """渲染分析结果"""

    if not results:
        st.warning(t("no_results", st.session_state.get("language", "zh"), "暂无分析结果"))
        return

    # 添加CSS确保结果内容不被右侧遮挡
    st.markdown("""
    <style>
    /* 确保分析结果内容有足够的右边距 */
    .element-container, .stMarkdown, .stExpander {
        margin-right: 1.5rem !important;
        padding-right: 0.5rem !important;
    }

    /* 特别处理展开组件 */
    .streamlit-expanderHeader {
        margin-right: 1rem !important;
    }

    /* 确保文本内容不被截断 */
    .stMarkdown p, .stMarkdown div {
        word-wrap: break-word !important;
        overflow-wrap: break-word !important;
    }
    </style>
    """, unsafe_allow_html=True)

    stock_symbol = results.get('stock_symbol', 'N/A')
    decision = results.get('decision', {})
    state = results.get('state', {})
    success = results.get('success', False)
    error = results.get('error')

    current_lang = st.session_state.get("language", "zh")

    st.markdown("---")
    st.header(f"📊 {stock_symbol} " + t("analysis_results", current_lang, "分析结果"))

    # 如果分析失败，显示错误信息
    if not success and error:
        st.error(f"❌ **{t('analysis_failed', current_lang, '分析失败')}**: {error}")
        st.info("💡 **Solution**: Check API keys and network connection." if current_lang != "zh" else "💡 **解决方案**: 请检查API密钥配置，确保网络连接正常，然后重新运行分析。")
        return

    # 投资决策摘要
    render_decision_summary(decision, stock_symbol)

    # 分析配置信息
    render_analysis_info(results)

    # 详细分析报告
    render_detailed_analysis(state)

    # 风险提示
    render_risk_warning()
    
    # 导出报告功能
    render_export_buttons(results)

def render_analysis_info(results):
    """渲染分析配置信息"""

    current_lang = st.session_state.get("language", "zh")

    with st.expander(f"📋 {t('analysis_config_info', current_lang, '分析配置信息')}", expanded=False):
        col1, col2, col3 = st.columns(3)

        with col1:
            llm_provider = results.get('llm_provider', 'dashscope')
            provider_name = {
                'dashscope': '阿里百炼 (Alibaba Bailian)',
                'google': 'Google AI',
                'qianfan': '文心一言 (Ernie Bot)'
            }.get(llm_provider, llm_provider)

            st.metric(
                label=t("llm_provider", current_lang, "LLM提供商"),
                value=provider_name,
                help=t("llm_provider_help", current_lang, "使用的AI模型提供商")
            )

        with col2:
            llm_model = results.get('llm_model', 'N/A')
            logger.debug(f"🔍 [DEBUG] llm_model from results: {llm_model}")
            model_display = {
                'qwen-turbo': 'Qwen Turbo',
                'qwen-plus': 'Qwen Plus',
                'qwen-max': 'Qwen Max',
                'gemini-2.0-flash': 'Gemini 2.0 Flash',
                'gemini-1.5-pro': 'Gemini 1.5 Pro',
                'gemini-1.5-flash': 'Gemini 1.5 Flash',
                'ERNIE-Speed-8K': 'ERNIE Speed 8K',
                'ERNIE-Lite-8K': 'ERNIE Lite 8K'
            }.get(llm_model, llm_model)

            st.metric(
                label=t("ai_model", current_lang, "AI模型"),
                value=model_display,
                help=t("ai_model_help", current_lang, "使用的具体AI模型")
            )

        with col3:
            analysts = results.get('analysts', [])
            logger.debug(f"🔍 [DEBUG] analysts from results: {analysts}")
            analysts_count = len(analysts) if analysts else 0

            st.metric(
                label=t("analysts_count", current_lang, "分析师数量"),
                value=f"{analysts_count}",
                help=t("analysts_count_help", current_lang, "参与分析的AI分析师数量")
            )

        # 显示分析师列表
        if analysts:
            st.write(f"**{t('participating_analysts', current_lang, '参与的分析师')}:**")

            # Note: These names are hardcoded in Chinese in the source data keys sometimes,
            # but we can translate the display names here.
            analyst_names_zh = {
                'market': '📈 市场技术分析师',
                'fundamentals': '💰 基本面分析师',
                'news': '📰 新闻分析师',
                'social_media': '💭 社交媒体分析师',
                'risk': '⚠️ 风险评估师'
            }

            analyst_names_en = {
                'market': '📈 Market Analyst',
                'fundamentals': '💰 Fundamental Analyst',
                'news': '📰 News Analyst',
                'social_media': '💭 Social Media Analyst',
                'risk': '⚠️ Risk Analyst'
            }

            analyst_names = analyst_names_zh if current_lang == "zh" else analyst_names_en

            analyst_list = [analyst_names.get(analyst, analyst) for analyst in analysts]
            st.write(" • ".join(analyst_list))

def render_decision_summary(decision, stock_symbol=None):
    """渲染投资决策摘要"""

    current_lang = st.session_state.get("language", "zh")

    st.subheader(f"🎯 {t('investment_decision_summary', current_lang, '投资决策摘要')}")

    # 如果没有决策数据，显示占位符
    if not decision:
        placeholder_title = t("waiting_for_decision", current_lang, "等待投资决策")
        placeholder_text = t("waiting_for_decision_text", current_lang, "分析完成后，投资决策将在此处显示")

        labels = [
            t("investment_suggestion", current_lang, "投资建议"),
            t("target_price", current_lang, "目标价位"),
            t("risk_rating", current_lang, "风险评级"),
            t("confidence", current_lang, "置信度")
        ]

        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
                    padding: 30px; border-radius: 15px; text-align: center;
                    border: 2px dashed #dee2e6; margin: 20px 0;">
            <h4 style="color: #6c757d; margin-bottom: 15px;">📊 {placeholder_title}</h4>
            <p style="color: #6c757d; font-size: 16px; margin-bottom: 20px;">
                {placeholder_text}
            </p>
            <div style="display: flex; justify-content: center; gap: 15px; flex-wrap: wrap;">
                <span style="background: white; padding: 8px 16px; border-radius: 20px;
                           color: #6c757d; font-size: 14px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    📊 {labels[0]}
                </span>
                <span style="background: white; padding: 8px 16px; border-radius: 20px;
                           color: #6c757d; font-size: 14px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    💰 {labels[1]}
                </span>
                <span style="background: white; padding: 8px 16px; border-radius: 20px;
                           color: #6c757d; font-size: 14px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    ⚖️ {labels[2]}
                </span>
                <span style="background: white; padding: 8px 16px; border-radius: 20px;
                           color: #6c757d; font-size: 14px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    🎯 {labels[3]}
                </span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        return

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        action = decision.get('action', 'N/A')

        # Translate action if needed
        # Assuming source is Chinese (from runner) or English
        if current_lang != "zh":
            # Map Chinese actions to English/Other
            zh_to_en = {
                '买入': 'BUY',
                '卖出': 'SELL',
                '持有': 'HOLD'
            }
            # Simple translation map for demo purposes
            # For comprehensive translation, use translator util
            action_display = zh_to_en.get(action, action)
        else:
            action_display = action

        st.metric(
            label=t("investment_suggestion", current_lang, "投资建议"),
            value=action_display,
            help=t("investment_suggestion_help", current_lang, "基于AI分析的投资建议")
        )

    with col2:
        confidence = decision.get('confidence', 0)
        if isinstance(confidence, (int, float)):
            confidence_str = f"{confidence:.1%}"
            confidence_delta = f"{confidence-0.5:.1%}" if confidence != 0 else None
        else:
            confidence_str = str(confidence)
            confidence_delta = None

        st.metric(
            label=t("confidence", current_lang, "置信度"),
            value=confidence_str,
            delta=confidence_delta,
            help=t("confidence_help", current_lang, "AI对分析结果的置信度")
        )

    with col3:
        risk_score = decision.get('risk_score', 0)
        if isinstance(risk_score, (int, float)):
            risk_str = f"{risk_score:.1%}"
            risk_delta = f"{risk_score-0.3:.1%}" if risk_score != 0 else None
        else:
            risk_str = str(risk_score)
            risk_delta = None

        st.metric(
            label=t("risk_score", current_lang, "风险评分"),
            value=risk_str,
            delta=risk_delta,
            delta_color="inverse",
            help=t("risk_score_help", current_lang, "投资风险评估分数")
        )

    with col4:
        target_price = decision.get('target_price')
        logger.debug(f"🔍 [DEBUG] target_price from decision: {target_price}, type: {type(target_price)}")
        logger.debug(f"🔍 [DEBUG] decision keys: {list(decision.keys()) if isinstance(decision, dict) else 'Not a dict'}")

        # 根据股票代码确定货币符号
        def is_china_stock(ticker_code):
            import re

            return re.match(r'^\d{6}$', str(ticker_code)) if ticker_code else False

        is_china = is_china_stock(stock_symbol)
        currency_symbol = "¥" if is_china else "$"

        # 处理目标价格显示
        if target_price is not None and isinstance(target_price, (int, float)) and target_price > 0:
            price_display = f"{currency_symbol}{target_price:.2f}"
            help_text = t("target_price_help", current_lang, "AI预测的目标价位")
        else:
            price_display = t("pending_analysis", current_lang, "待分析")
            help_text = t("target_price_pending_help", current_lang, "目标价位需要更详细的分析才能确定")

        st.metric(
            label=t("target_price", current_lang, "目标价位"),
            value=price_display,
            help=help_text
        )
    
    # 分析推理
    if 'reasoning' in decision and decision['reasoning']:
        with st.expander(f"🧠 {t('ai_reasoning', current_lang, 'AI分析推理')}", expanded=True):
            reasoning_text = decision['reasoning']
            if current_lang != "zh":
                # Translate reasoning if not Chinese
                translator = get_translator()
                reasoning_text = translator.translate(reasoning_text, current_lang, use_llm=True)
            st.markdown(reasoning_text)

def render_detailed_analysis(state):
    """渲染详细分析报告"""

    current_lang = st.session_state.get("language", "zh")
    translator = get_translator()

    st.subheader(f"📋 {t('detailed_analysis_report', current_lang, '详细分析报告')}")

    # 添加自定义CSS样式美化标签页
    st.markdown("""
    <style>
    /* 标签页容器样式 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #f8f9fa;
        padding: 8px;
        border-radius: 10px;
        margin-bottom: 20px;
    }

    /* 单个标签页样式 */
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        padding: 8px 16px;
        background-color: #ffffff;
        border-radius: 8px;
        border: 1px solid #e1e5e9;
        color: #495057;
        font-weight: 500;
        transition: all 0.3s ease;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }

    /* 标签页悬停效果 */
    .stTabs [data-baseweb="tab"]:hover {
        background-color: #e3f2fd;
        border-color: #2196f3;
        transform: translateY(-1px);
        box-shadow: 0 2px 8px rgba(33,150,243,0.2);
    }

    /* 选中的标签页样式 */
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        color: white !important;
        border-color: #667eea !important;
        box-shadow: 0 4px 12px rgba(102,126,234,0.3) !important;
        transform: translateY(-2px);
    }

    /* 标签页内容区域 */
    .stTabs [data-baseweb="tab-panel"] {
        padding: 20px;
        background-color: #ffffff;
        border-radius: 10px;
        border: 1px solid #e1e5e9;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }

    /* 标签页文字样式 */
    .stTabs [data-baseweb="tab"] p {
        margin: 0;
        font-size: 14px;
        font-weight: 600;
    }

    /* 选中标签页的文字样式 */
    .stTabs [aria-selected="true"] p {
        color: white !important;
        text-shadow: 0 1px 2px rgba(0,0,0,0.1);
    }
    </style>
    """, unsafe_allow_html=True)

    # 调试信息：显示实际的状态键
    if st.checkbox(t("debug_info", current_lang, "🔍 显示调试信息"), key="debug_state_keys"):
        st.write("**实际状态中的键：**")
        st.write(list(state.keys()))
        st.write("**各键的数据类型和内容预览：**")
        for key, value in state.items():
            if isinstance(value, str):
                preview = value[:100] + "..." if len(value) > 100 else value
                st.write(f"- `{key}`: {type(value).__name__} ({len(value)} 字符) - {preview}")
            elif isinstance(value, dict):
                st.write(f"- `{key}`: {type(value).__name__} - 包含键: {list(value.keys())}")
            else:
                st.write(f"- `{key}`: {type(value).__name__} - {str(value)[:100]}")
        st.markdown("---")
    
    # 模块标题翻译字典
    titles_zh = {
        'market_report': '📈 市场技术分析',
        'fundamentals_report': '💰 基本面分析',
        'sentiment_report': '💭 市场情绪分析',
        'news_report': '📰 新闻事件分析',
        'risk_assessment': '⚠️ 风险评估',
        'investment_plan': '📋 投资建议',
        'investment_debate_state': '🔬 研究团队决策',
        'trader_investment_plan': '💼 交易团队计划',
        'risk_debate_state': '⚖️ 风险管理团队',
        'final_trade_decision': '🎯 最终交易决策'
    }

    titles_en = {
        'market_report': '📈 Technical Analysis',
        'fundamentals_report': '💰 Fundamental Analysis',
        'sentiment_report': '💭 Sentiment Analysis',
        'news_report': '📰 News Analysis',
        'risk_assessment': '⚠️ Risk Assessment',
        'investment_plan': '📋 Investment Plan',
        'investment_debate_state': '🔬 Research Team Decision',
        'trader_investment_plan': '💼 Trader Plan',
        'risk_debate_state': '⚖️ Risk Mgmt Team',
        'final_trade_decision': '🎯 Final Decision'
    }

    titles = titles_zh if current_lang == "zh" else titles_en

    # 定义分析模块
    analysis_modules = [
        {'key': 'market_report', 'title': titles['market_report'], 'icon': '📈', 'description': 'Technical indicators, trends, support/resistance' if current_lang != 'zh' else '技术指标、价格趋势、支撑阻力位分析'},
        {'key': 'fundamentals_report', 'title': titles['fundamentals_report'], 'icon': '💰', 'description': 'Financials, valuation, profitability' if current_lang != 'zh' else '财务数据、估值水平、盈利能力分析'},
        {'key': 'sentiment_report', 'title': titles['sentiment_report'], 'icon': '💭', 'description': 'Investor sentiment, social media metrics' if current_lang != 'zh' else '投资者情绪、社交媒体情绪指标'},
        {'key': 'news_report', 'title': titles['news_report'], 'icon': '📰', 'description': 'News events, market impact' if current_lang != 'zh' else '相关新闻事件、市场动态影响分析'},
        {'key': 'risk_assessment', 'title': titles['risk_assessment'], 'icon': '⚠️', 'description': 'Risk factors, risk rating' if current_lang != 'zh' else '风险因素识别、风险等级评估'},
        {'key': 'investment_plan', 'title': titles['investment_plan'], 'icon': '📋', 'description': 'Investment strategy, position management' if current_lang != 'zh' else '具体投资策略、仓位管理建议'},
        {'key': 'investment_debate_state', 'title': titles['investment_debate_state'], 'icon': '🔬', 'description': 'Bull/Bear debate, Manager decision' if current_lang != 'zh' else '多头/空头研究员辩论分析，研究经理综合决策'},
        {'key': 'trader_investment_plan', 'title': titles['trader_investment_plan'], 'icon': '💼', 'description': 'Execution plan by Trader' if current_lang != 'zh' else '专业交易员制定的具体交易执行计划'},
        {'key': 'risk_debate_state', 'title': titles['risk_debate_state'], 'icon': '⚖️', 'description': 'Risk analysts assessment' if current_lang != 'zh' else '激进/保守/中性分析师风险评估，投资组合经理最终决策'},
        {'key': 'final_trade_decision', 'title': titles['final_trade_decision'], 'icon': '🎯', 'description': 'Comprehensive final decision' if current_lang != 'zh' else '综合所有团队分析后的最终投资决策'}
    ]
    
    # 过滤出有数据的模块
    available_modules = []
    for module in analysis_modules:
        if module['key'] in state and state[module['key']]:
            # 检查字典类型的数据是否有实际内容
            if isinstance(state[module['key']], dict):
                # 对于字典，检查是否有非空的值
                has_content = any(v for v in state[module['key']].values() if v)
                if has_content:
                    available_modules.append(module)
            else:
                # 对于字符串或其他类型，直接添加
                available_modules.append(module)

    if not available_modules:
        # 显示占位符而不是演示数据
        render_analysis_placeholder()
        return

    # 只为有数据的模块创建标签页
    tabs = st.tabs([module['title'] for module in available_modules])

    for i, (tab, module) in enumerate(zip(tabs, available_modules)):
        with tab:
            # 在内容区域显示图标和描述
            st.markdown(f"## {module['icon']} {module['title']}")
            st.markdown(f"*{module['description']}*")
            st.markdown("---")

            # 格式化显示内容
            content = state[module['key']]

            # 翻译内容（如果需要）
            def translate_if_needed(text):
                if not isinstance(text, str):
                    return text
                if current_lang == "zh":
                    return text
                # Use Gemini/Cloud API for report translation
                # Add a spinner because this might take time
                with st.spinner(f"Translating {module['title']}..."):
                    return translator.translate(text, current_lang, use_llm=True)

            if isinstance(content, str):
                st.markdown(translate_if_needed(content))
            elif isinstance(content, dict):
                # 特殊处理团队决策报告的字典结构
                if module['key'] == 'investment_debate_state':
                    render_investment_debate_content(content, current_lang, translator)
                elif module['key'] == 'risk_debate_state':
                    render_risk_debate_content(content, current_lang, translator)
                else:
                    # 普通字典格式化显示
                    for key, value in content.items():
                        st.subheader(key.replace('_', ' ').title())
                        st.write(translate_if_needed(str(value)))
            else:
                st.write(content)

def render_investment_debate_content(content, lang="zh", translator=None):
    """渲染研究团队决策内容"""

    def tr(text):
        if lang == "zh": return text
        return translator.translate(text, lang, use_llm=True) if translator else text

    titles = {
        'bull': "📈 多头研究员分析" if lang == "zh" else "📈 Bull Researcher Analysis",
        'bear': "📉 空头研究员分析" if lang == "zh" else "📉 Bear Researcher Analysis",
        'judge': "🎯 研究经理综合决策" if lang == "zh" else "🎯 Research Manager Decision"
    }

    if content.get('bull_history'):
        st.subheader(titles['bull'])
        st.markdown(tr(content['bull_history']))
        st.markdown("---")

    if content.get('bear_history'):
        st.subheader(titles['bear'])
        st.markdown(tr(content['bear_history']))
        st.markdown("---")

    if content.get('judge_decision'):
        st.subheader(titles['judge'])
        st.markdown(tr(content['judge_decision']))

def render_risk_debate_content(content, lang="zh", translator=None):
    """渲染风险管理团队决策内容"""

    def tr(text):
        if lang == "zh": return text
        return translator.translate(text, lang, use_llm=True) if translator else text

    titles = {
        'risky': "🚀 激进分析师评估" if lang == "zh" else "🚀 Aggressive Analyst Assessment",
        'safe': "🛡️ 保守分析师评估" if lang == "zh" else "🛡️ Conservative Analyst Assessment",
        'neutral': "⚖️ 中性分析师评估" if lang == "zh" else "⚖️ Neutral Analyst Assessment",
        'judge': "🎯 投资组合经理最终决策" if lang == "zh" else "🎯 Portfolio Manager Final Decision"
    }

    if content.get('risky_history'):
        st.subheader(titles['risky'])
        st.markdown(tr(content['risky_history']))
        st.markdown("---")

    if content.get('safe_history'):
        st.subheader(titles['safe'])
        st.markdown(tr(content['safe_history']))
        st.markdown("---")

    if content.get('neutral_history'):
        st.subheader(titles['neutral'])
        st.markdown(tr(content['neutral_history']))
        st.markdown("---")

    if content.get('judge_decision'):
        st.subheader(titles['judge'])
        st.markdown(tr(content['judge_decision']))

def render_analysis_placeholder():
    """渲染分析占位符"""

    current_lang = st.session_state.get("language", "zh")

    title = t("waiting_for_data", current_lang, "等待分析数据")
    desc = t("waiting_for_data_desc", current_lang, "请先配置API密钥并运行股票分析，分析完成后详细报告将在此处显示")

    labels = {
        'tech': t("tech_analysis", current_lang, "技术分析"),
        'fund': t("fund_analysis", current_lang, "基本面分析"),
        'news': t("news_analysis", current_lang, "新闻分析"),
        'risk': t("risk_analysis", current_lang, "风险评估")
    }

    tip = t("analysis_tip", current_lang, "配置API密钥后，系统将生成包含多个智能体团队分析的详细投资报告")

    st.markdown(f"""
    <div style="text-align: center; padding: 40px; background-color: #f8f9fa; border-radius: 10px; border: 2px dashed #dee2e6;">
        <h3 style="color: #6c757d; margin-bottom: 20px;">📊 {title}</h3>
        <p style="color: #6c757d; font-size: 16px; margin-bottom: 30px;">
            {desc}
        </p>

        <div style="display: flex; justify-content: center; gap: 20px; flex-wrap: wrap; margin-bottom: 30px;">
            <div style="background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); min-width: 150px;">
                <div style="font-size: 24px; margin-bottom: 8px;">📈</div>
                <div style="font-weight: bold; color: #495057;">{labels['tech']}</div>
            </div>

            <div style="background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); min-width: 150px;">
                <div style="font-size: 24px; margin-bottom: 8px;">💰</div>
                <div style="font-weight: bold; color: #495057;">{labels['fund']}</div>
            </div>

            <div style="background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); min-width: 150px;">
                <div style="font-size: 24px; margin-bottom: 8px;">📰</div>
                <div style="font-weight: bold; color: #495057;">{labels['news']}</div>
            </div>

            <div style="background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); min-width: 150px;">
                <div style="font-size: 24px; margin-bottom: 8px;">⚖️</div>
                <div style="font-weight: bold; color: #495057;">{labels['risk']}</div>
            </div>
        </div>

        <div style="background: #e3f2fd; padding: 15px; border-radius: 8px; margin-top: 20px;">
            <p style="color: #1976d2; margin: 0; font-size: 14px;">
                💡 <strong>Tip</strong>: {tip}
            </p>
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_risk_warning():
    """渲染风险提示"""

    current_lang = st.session_state.get("language", "zh")

    st.markdown("---")
    st.subheader(f"⚠️ {t('important_risk_warning', current_lang, '重要风险提示')}")

    if current_lang == "zh":
        st.error("""
        **投资风险提示**:
        - **仅供参考**: 本分析结果仅供参考，不构成投资建议
        - **投资风险**: 股票投资有风险，可能导致本金损失
        - **理性决策**: 请结合多方信息进行理性投资决策
        - **专业咨询**: 重大投资决策建议咨询专业财务顾问
        - **自担风险**: 投资决策及其后果由投资者自行承担
        """)
    else:
        st.error("""
        **Investment Risk Warning**:
        - **For Reference Only**: This analysis is for reference only and does not constitute investment advice.
        - **Investment Risk**: Stock investment carries risks, including potential loss of principal.
        - **Rational Decision**: Please combine multiple sources of information for rational investment decisions.
        - **Professional Consultation**: For major investment decisions, please consult a professional financial advisor.
        - **Self-responsibility**: Investment decisions and their consequences are borne by the investor.
        """)

    # 添加时间戳
    time_label = t("generated_time", current_lang, "分析生成时间")
    st.caption(f"{time_label}: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

def create_price_chart(price_data):
    """创建价格走势图"""
    
    if not price_data:
        return None
    
    fig = go.Figure()
    
    # 添加价格线
    fig.add_trace(go.Scatter(
        x=price_data['date'],
        y=price_data['price'],
        mode='lines',
        name='股价',
        line=dict(color='#1f77b4', width=2)
    ))
    
    # 设置图表样式
    fig.update_layout(
        title="股价走势图",
        xaxis_title="日期",
        yaxis_title="价格 ($)",
        hovermode='x unified',
        showlegend=True
    )
    
    return fig

def create_sentiment_gauge(sentiment_score):
    """创建情绪指标仪表盘"""
    
    if sentiment_score is None:
        return None
    
    fig = go.Figure(go.Indicator(
        mode = "gauge+number+delta",
        value = sentiment_score,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': "市场情绪指数"},
        delta = {'reference': 50},
        gauge = {
            'axis': {'range': [None, 100]},
            'bar': {'color': "darkblue"},
            'steps': [
                {'range': [0, 25], 'color': "lightgray"},
                {'range': [25, 50], 'color': "gray"},
                {'range': [50, 75], 'color': "lightgreen"},
                {'range': [75, 100], 'color': "green"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': 90
            }
        }
    ))
    
    return fig
