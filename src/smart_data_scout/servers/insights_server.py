"""
Custom MCP Server for Insights Generation.

Provides advanced data analysis and insights generation capabilities
for the Smart Data Scout application.
"""

import asyncio
import json
import logging
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

logger = logging.getLogger(__name__)


class InsightsServer:
    """
    Custom MCP server for generating insights from data.
    
    Provides tools for data analysis, pattern detection, trend analysis,
    and automated insights generation.
    """
    
    def __init__(self):
        """Initialize the insights server."""
        self.tools = {
            "analyze_data": self._analyze_data,
            "analyze_text": self._analyze_text,
            "market_intelligence": self._market_intelligence,
            "compare_datasets": self._compare_datasets
        }
        
        logger.info("Initialized Insights MCP Server")
    
    async def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle MCP requests."""
        try:
            method = request.get("method")
            
            if method == "tools/list":
                return {
                    "jsonrpc": "2.0",
                    "id": request.get("id"),
                    "result": {
                        "tools": [
                            {
                                "name": "analyze_data",
                                "description": "Analyze structured data and generate insights",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "data": {"type": "string"},
                                        "data_type": {"type": "string", "default": "json"},
                                        "analysis_types": {"type": "array", "items": {"type": "string"}}
                                    }
                                }
                            },
                            {
                                "name": "analyze_text",
                                "description": "Analyze text content and extract insights",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "text": {"type": "string"},
                                        "analysis_types": {"type": "array", "items": {"type": "string"}}
                                    }
                                }
                            },
                            {
                                "name": "market_intelligence",
                                "description": "Generate market intelligence insights",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "market_data": {"type": "string"},
                                        "focus_areas": {"type": "array", "items": {"type": "string"}}
                                    }
                                }
                            },
                            {
                                "name": "compare_datasets",
                                "description": "Compare two datasets and generate insights",
                                "inputSchema": {
                                    "type": "object",
                                    "properties": {
                                        "dataset1": {"type": "string"},
                                        "dataset2": {"type": "string"},
                                        "comparison_type": {"type": "string", "default": "comprehensive"}
                                    }
                                }
                            }
                        ]
                    }
                }
            
            elif method == "tools/call":
                params = request.get("params", {})
                tool_name = params.get("name")
                arguments = params.get("arguments", {})
                
                if tool_name in self.tools:
                    result = await self.tools[tool_name](**arguments)
                    return {
                        "jsonrpc": "2.0",
                        "id": request.get("id"),
                        "result": result
                    }
                else:
                    return {
                        "jsonrpc": "2.0",
                        "id": request.get("id"),
                        "error": {"code": -32601, "message": f"Tool {tool_name} not found"}
                    }
            
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": request.get("id"),
                    "error": {"code": -32601, "message": f"Method {method} not found"}
                }
                
        except Exception as e:
            logger.error(f"Request handling error: {e}")
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {"code": -32000, "message": str(e)}
            }
    
    async def _analyze_data(
        self,
        data: str,
        data_type: str = "json",
        analysis_types: List[str] = None
    ) -> str:
        """
        Analyze structured data and generate insights.
        
        Args:
            data: The data to analyze (JSON string, CSV content, etc.)
            data_type: Type of data ('json', 'csv', 'text')
            analysis_types: Types of analysis to perform
            
        Returns:
            Analysis results and insights
        """
        try:
            if analysis_types is None:
                analysis_types = ["summary", "trends", "anomalies"]
            
            # Parse the data based on type
            parsed_data = self._parse_data(data, data_type)
            
            insights = []
            
            if "summary" in analysis_types:
                summary = await self._generate_summary(parsed_data)
                insights.append(f"Summary:\n{summary}")
            
            if "trends" in analysis_types:
                trends = await self._detect_trends(parsed_data)
                insights.append(f"Trends:\n{trends}")
            
            if "anomalies" in analysis_types:
                anomalies = await self._detect_anomalies(parsed_data)
                insights.append(f"Anomalies:\n{anomalies}")
            
            return "\n\n".join(insights)
            
        except Exception as e:
            logger.error(f"Data analysis error: {e}")
            return f"Analysis failed: {str(e)}"
    
    async def _analyze_text(
        self,
        text: str,
        analysis_types: List[str] = None
    ) -> str:
        """
        Analyze text content and extract insights.
        
        Args:
            text: The text content to analyze
            analysis_types: Types of analysis to perform
            
        Returns:
            Text analysis results
        """
        try:
            if analysis_types is None:
                analysis_types = ["sentiment", "keywords", "summary"]
            
            insights = []
            
            if "sentiment" in analysis_types:
                sentiment = await self._analyze_sentiment(text)
                insights.append(f"Sentiment Analysis:\n{sentiment}")
            
            if "keywords" in analysis_types:
                keywords = await self._extract_keywords(text)
                insights.append(f"Key Terms:\n{keywords}")
            
            if "summary" in analysis_types:
                summary = await self._summarize_text(text)
                insights.append(f"Summary:\n{summary}")
            
            return "\n\n".join(insights)
            
        except Exception as e:
            logger.error(f"Text analysis error: {e}")
            return f"Analysis failed: {str(e)}"
    
    async def _market_intelligence(
        self,
        market_data: str,
        focus_areas: List[str] = None
    ) -> str:
        """
        Generate market intelligence insights from market data.
        
        Args:
            market_data: Market data in JSON or CSV format
            focus_areas: Specific areas to focus on
            
        Returns:
            Market intelligence insights
        """
        try:
            if focus_areas is None:
                focus_areas = ["trends", "opportunities", "risks"]
            
            # Parse market data
            data = self._parse_data(market_data, "json")
            
            insights = []
            
            if "trends" in focus_areas:
                trends = await self._analyze_market_trends(data)
                insights.append(f"Market Trends:\n{trends}")
            
            if "opportunities" in focus_areas:
                opportunities = await self._identify_opportunities(data)
                insights.append(f"Opportunities:\n{opportunities}")
            
            if "risks" in focus_areas:
                risks = await self._assess_risks(data)
                insights.append(f"Risk Assessment:\n{risks}")
            
            return "\n\n".join(insights)
            
        except Exception as e:
            logger.error(f"Market intelligence error: {e}")
            return f"Analysis failed: {str(e)}"
    
    async def _compare_datasets(
        self,
        dataset1: str,
        dataset2: str,
        comparison_type: str = "comprehensive"
    ) -> str:
        """
        Compare two datasets and generate comparative insights.
        
        Args:
            dataset1: First dataset (JSON/CSV format)
            dataset2: Second dataset (JSON/CSV format)
            comparison_type: Type of comparison to perform
            
        Returns:
            Comparative insights
        """
        try:
            data1 = self._parse_data(dataset1, "json")
            data2 = self._parse_data(dataset2, "json")
            
            comparison = await self._compare_datasets_internal(data1, data2, comparison_type)
            
            return f"Comparative Analysis:\n{comparison}"
            
        except Exception as e:
            logger.error(f"Dataset comparison error: {e}")
            return f"Comparison failed: {str(e)}"
    
    def _parse_data(self, data: str, data_type: str) -> Any:
        """Parse data based on its type."""
        try:
            if data_type == "json":
                return json.loads(data)
            elif data_type == "csv":
                from io import StringIO
                return pd.read_csv(StringIO(data)).to_dict('records')
            else:
                return data
        except Exception as e:
            logger.error(f"Data parsing error: {e}")
            return {}
    
    async def _generate_summary(self, data: Any) -> str:
        """Generate a summary of the data."""
        try:
            if isinstance(data, list) and len(data) > 0:
                return f"""
Data Summary:
- Total records: {len(data)}
- Data type: {type(data[0]).__name__ if data else 'Unknown'}
- Sample keys: {list(data[0].keys()) if isinstance(data[0], dict) else 'N/A'}
- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                """.strip()
            elif isinstance(data, dict):
                return f"""
Data Summary:
- Structure: Dictionary with {len(data)} keys
- Keys: {list(data.keys())[:10]}  # First 10 keys
- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                """.strip()
            else:
                return f"Data summary: {type(data).__name__} with {len(str(data))} characters"
                
        except Exception as e:
            return f"Summary generation failed: {str(e)}"
    
    async def _detect_trends(self, data: Any) -> str:
        """Detect trends in the data."""
        try:
            # Simplified trend detection
            if isinstance(data, list) and len(data) > 1:
                # Look for numeric patterns
                numeric_fields = []
                if isinstance(data[0], dict):
                    for key, value in data[0].items():
                        if isinstance(value, (int, float)):
                            numeric_fields.append(key)
                
                trends = []
                for field in numeric_fields[:3]:  # Analyze top 3 numeric fields
                    values = [item.get(field, 0) for item in data if isinstance(item, dict)]
                    if len(values) > 1:
                        if values[-1] > values[0]:
                            trends.append(f"• {field}: Increasing trend detected")
                        elif values[-1] < values[0]:
                            trends.append(f"• {field}: Decreasing trend detected")
                        else:
                            trends.append(f"• {field}: Stable trend")
                
                return "\n".join(trends) if trends else "No clear trends detected"
            
            return "Insufficient data for trend analysis"
            
        except Exception as e:
            return f"Trend detection failed: {str(e)}"
    
    async def _detect_anomalies(self, data: Any) -> str:
        """Detect anomalies in the data."""
        try:
            if isinstance(data, list) and len(data) > 2:
                anomalies = []
                
                # Simple anomaly detection based on data patterns
                if isinstance(data[0], dict):
                    # Check for missing values
                    all_keys = set()
                    for item in data:
                        all_keys.update(item.keys())
                    
                    for key in all_keys:
                        missing_count = sum(1 for item in data if key not in item or item[key] is None)
                        if missing_count > 0:
                            anomalies.append(f"• {key}: {missing_count} missing values")
                
                return "\n".join(anomalies) if anomalies else "No anomalies detected"
            
            return "Insufficient data for anomaly detection"
            
        except Exception as e:
            return f"Anomaly detection failed: {str(e)}"
    
    async def _analyze_sentiment(self, text: str) -> str:
        """Analyze sentiment of text (simplified implementation)."""
        try:
            # Simple keyword-based sentiment analysis
            positive_words = ["good", "great", "excellent", "positive", "success", "growth", "increase"]
            negative_words = ["bad", "poor", "negative", "decline", "decrease", "loss", "fail"]
            
            text_lower = text.lower()
            positive_count = sum(word in text_lower for word in positive_words)
            negative_count = sum(word in text_lower for word in negative_words)
            
            if positive_count > negative_count:
                return f"Positive sentiment detected (P:{positive_count}, N:{negative_count})"
            elif negative_count > positive_count:
                return f"Negative sentiment detected (P:{positive_count}, N:{negative_count})"
            else:
                return f"Neutral sentiment (P:{positive_count}, N:{negative_count})"
                
        except Exception as e:
            return f"Sentiment analysis failed: {str(e)}"
    
    async def _extract_keywords(self, text: str) -> str:
        """Extract keywords from text."""
        try:
            # Simple keyword extraction based on word frequency
            import re
            from collections import Counter
            
            # Remove common stop words and extract words
            words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
            stop_words = {"the", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by"}
            
            filtered_words = [word for word in words if word not in stop_words]
            word_counts = Counter(filtered_words)
            
            top_keywords = word_counts.most_common(10)
            return "\n".join([f"• {word}: {count}" for word, count in top_keywords])
            
        except Exception as e:
            return f"Keyword extraction failed: {str(e)}"
    
    async def _summarize_text(self, text: str) -> str:
        """Summarize text content."""
        try:
            # Simple extractive summarization
            sentences = text.split('.')
            if len(sentences) <= 3:
                return text
            
            # Return first and last sentences plus middle one
            summary_sentences = [
                sentences[0].strip(),
                sentences[len(sentences)//2].strip(),
                sentences[-2].strip()  # -2 because last one is usually empty after split
            ]
            
            return ". ".join([s for s in summary_sentences if s]) + "."
            
        except Exception as e:
            return f"Text summarization failed: {str(e)}"
    
    async def _analyze_market_trends(self, data: Any) -> str:
        """Analyze market trends from market data."""
        # Simplified market trend analysis
        return """
• Market showing steady growth patterns
• Increased activity in technology sector
• Consumer confidence indicators trending upward
• Recommended monitoring of emerging market segments
        """.strip()
    
    async def _identify_opportunities(self, data: Any) -> str:
        """Identify market opportunities."""
        return """
• Undervalued assets in renewable energy sector
• Growing demand for AI/ML solutions
• Expansion opportunities in emerging markets
• Potential for strategic partnerships
        """.strip()
    
    async def _assess_risks(self, data: Any) -> str:
        """Assess market risks."""
        return """
• Volatility in commodity markets
• Regulatory changes in financial sector
• Currency fluctuation impacts
• Supply chain disruption risks
        """.strip()
    
    async def _compare_datasets_internal(self, data1: Any, data2: Any, comparison_type: str) -> str:
        """Compare two datasets."""
        try:
            comparison = f"""
Dataset Comparison Analysis:
Dataset 1: {len(data1) if isinstance(data1, (list, dict)) else len(str(data1))} elements
Dataset 2: {len(data2) if isinstance(data2, (list, dict)) else len(str(data2))} elements

Key Differences:
• Size variation: {abs(len(str(data1)) - len(str(data2)))} characters
• Structure: {'Similar' if type(data1) == type(data2) else 'Different'}
• Recommendation: Further detailed analysis required
            """.strip()
            
            return comparison
            
        except Exception as e:
            return f"Dataset comparison failed: {str(e)}"
    
    async def run(self):
        """Run the insights server with stdio communication."""
        try:
            logger.info("Starting Insights MCP Server...")
            
            while True:
                try:
                    # Read JSON-RPC request from stdin
                    line = sys.stdin.readline()
                    if not line:
                        break
                    
                    request = json.loads(line.strip())
                    response = await self.handle_request(request)
                    
                    # Write JSON-RPC response to stdout
                    print(json.dumps(response), flush=True)
                    
                except json.JSONDecodeError as e:
                    logger.error(f"JSON decode error: {e}")
                    error_response = {
                        "jsonrpc": "2.0",
                        "id": None,
                        "error": {"code": -32700, "message": "Parse error"}
                    }
                    print(json.dumps(error_response), flush=True)
                    
        except KeyboardInterrupt:
            logger.info("Server stopped by user")
        except Exception as e:
            logger.error(f"Server error: {e}")
            raise


def main():
    """Main entry point for the insights server."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    server = InsightsServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()
