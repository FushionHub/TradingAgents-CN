"""
Translation Utility for TradingAgents
Provides support for both Google Cloud Translation API and Gemini LLM Translation.
"""

import os
import json
import hashlib
import threading
from typing import Optional, Dict, List, Any
import logging
from concurrent.futures import ThreadPoolExecutor

# Import Google Cloud Translation (conditionally)
try:
    from google.cloud import translate_v2 as translate
    GOOGLE_CLOUD_TRANSLATE_AVAILABLE = True
except ImportError:
    GOOGLE_CLOUD_TRANSLATE_AVAILABLE = False

# Import Google Generative AI (conditionally)
try:
    import google.generativeai as genai
    from langchain_google_genai import ChatGoogleGenerativeAI
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

logger = logging.getLogger("web")

class Translator:
    """
    Handles text translation using either Google Cloud Translate API or Gemini LLM.
    Includes caching to minimize API calls and costs.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(Translator, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.cache: Dict[str, str] = {}
        self.cloud_client = None
        self.llm_client = None
        self._init_clients()
        self._initialized = True

    def _init_clients(self):
        """Initialize translation clients"""
        # Initialize Google Cloud Translation Client
        if GOOGLE_CLOUD_TRANSLATE_AVAILABLE:
            try:
                # Expects GOOGLE_APPLICATION_CREDENTIALS env var or default credentials
                self.cloud_client = translate.Client()
                logger.info("✅ Google Cloud Translation API initialized")
            except Exception as e:
                logger.warning(f"⚠️ Google Cloud Translation API initialization failed: {e}")
                self.cloud_client = None

        # Initialize Gemini LLM Client
        if GEMINI_AVAILABLE:
            api_key = os.getenv("GOOGLE_API_KEY")
            if api_key:
                try:
                    genai.configure(api_key=api_key)
                    self.llm_client = ChatGoogleGenerativeAI(
                        model="gemini-2.0-flash",
                        google_api_key=api_key,
                        temperature=0.1
                    )
                    logger.info("✅ Gemini Translation (via LangChain) initialized")
                except Exception as e:
                    logger.warning(f"⚠️ Gemini Translation initialization failed: {e}")
                    self.llm_client = None
            else:
                logger.warning("⚠️ GOOGLE_API_KEY not found. Gemini Translation unavailable.")

    def _get_cache_key(self, text: str, target_lang: str) -> str:
        """Generate a unique cache key for the text and target language"""
        content_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
        return f"{target_lang}:{content_hash}"

    def translate(self, text: str, target_language: str = "zh", use_llm: bool = False) -> str:
        """
        Translate text to target language.

        Args:
            text: Text to translate
            target_language: Target language code (e.g., 'en', 'zh', 'es')
            use_llm: Whether to force using LLM (good for long context or specialized terms)

        Returns:
            Translated text
        """
        if not text or not text.strip():
            return text

        # Check cache
        cache_key = self._get_cache_key(text, target_language)
        if cache_key in self.cache:
            return self.cache[cache_key]

        result = text

        # Determine strategy
        if use_llm and self.llm_client:
            result = self._translate_with_llm(text, target_language)
        elif self.cloud_client:
            result = self._translate_with_cloud(text, target_language)
        elif self.llm_client:
            # Fallback to LLM if Cloud API is not available
            result = self._translate_with_llm(text, target_language)
        else:
            logger.warning("⚠️ No translation service available. Returning original text.")
            return text

        # Update cache
        if result:
            self.cache[cache_key] = result

        return result

    def _translate_with_cloud(self, text: str, target_language: str) -> str:
        """Use Google Cloud Translation API"""
        try:
            # Handle zh-CN/zh-TW mapping for Cloud API
            if target_language == "zh":
                target = "zh-CN"
            else:
                target = target_language

            result = self.cloud_client.translate(text, target_language=target)
            return result['translatedText']
        except Exception as e:
            logger.error(f"❌ Cloud Translation API failed: {e}")
            # Fallback to LLM if available
            if self.llm_client:
                logger.info("🔄 Falling back to Gemini LLM for translation")
                return self._translate_with_llm(text, target_language)
            return text

    def _translate_with_llm(self, text: str, target_language: str) -> str:
        """Use Gemini LLM for translation"""
        try:
            lang_map = {
                "zh": "Chinese (Simplified)",
                "en": "English",
                "es": "Spanish",
                "fr": "French",
                "de": "German",
                "ja": "Japanese",
                "ko": "Korean",
                "ru": "Russian"
            }

            target_lang_name = lang_map.get(target_language, target_language)

            prompt = f"""
            Translate the following text into {target_lang_name}.
            Maintain the original markdown formatting if present.
            Do not add any explanations or notes, just the translated text.

            Text to translate:
            {text}
            """

            response = self.llm_client.invoke(prompt)
            return response.content
        except Exception as e:
            logger.error(f"❌ Gemini Translation failed: {e}")
            return text

# Singleton instance
translator = Translator()

def get_translator():
    return translator

# Simple UI String Dictionary for common elements (Lightweight i18n)
UI_STRINGS = {
    "zh": {
        "stock_analysis": "股票分析",
        "config_management": "配置管理",
        "cache_management": "缓存管理",
        "token_stats": "Token统计",
        "operation_logs": "操作日志",
        "analysis_results": "分析结果",
        "system_status": "系统状态",
        "start_analysis": "🚀 开始分析",
        "analyzing": "🔄 正在分析...",
        "analysis_complete": "✅ 分析完成",
        "analysis_failed": "❌ 分析失败",
        "input_stock_code": "输入股票代码",
        "select_analysts": "选择分析师",
        "research_depth": "研究深度",
        "language": "语言",
        "interface_language": "界面语言"
    },
    "en": {
        "stock_analysis": "Stock Analysis",
        "config_management": "Configuration",
        "cache_management": "Cache Management",
        "token_stats": "Token Statistics",
        "operation_logs": "Operation Logs",
        "analysis_results": "Analysis Results",
        "system_status": "System Status",
        "start_analysis": "🚀 Start Analysis",
        "analyzing": "🔄 Analyzing...",
        "analysis_complete": "✅ Analysis Complete",
        "analysis_failed": "❌ Analysis Failed",
        "input_stock_code": "Enter Stock Code",
        "select_analysts": "Select Analysts",
        "research_depth": "Research Depth",
        "language": "Language",
        "interface_language": "Interface Language"
    }
    # Add other languages as needed
}

def t(key: str, lang: str = "zh", default: str = None) -> str:
    """Get translated UI string"""
    if lang not in UI_STRINGS:
        lang = "zh"  # Fallback to Chinese as it's the base

    return UI_STRINGS.get(lang, {}).get(key, default or key)
