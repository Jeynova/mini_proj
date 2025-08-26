#!/usr/bin/env python3
"""
Advanced Data Intelligence MCP Server

A sophisticated MCP server that provides advanced data processing, analysis,
and intelligence capabilities including web scraping, API integration,
data transformation, and automated reporting.
"""

import asyncio
import json
import logging
import sqlite3
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urljoin, urlparse

import aiohttp
import pandas as pd
import requests
from bs4 import BeautifulSoup


class DataIntelligenceServer:
    """
    Advanced Data Intelligence MCP Server
    
    Provides sophisticated data processing and intelligence tools:
    1. Smart Web Data Extractor - Intelligent web scraping with content analysis
    2. Multi-Source Data Aggregator - Combine data from multiple APIs/sources
    3. Intelligent Data Profiler - Deep data analysis with insights
    4. Automated Report Generator - Generate comprehensive reports
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session_data = {}
        self.temp_db = None
        self._setup_temp_db()
    
    def _setup_temp_db(self):
        """Setup temporary SQLite database for session data."""
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        conn = sqlite3.connect(self.temp_db.name)
        
        # Create tables for different data types
        conn.execute('''
            CREATE TABLE scraped_data (
                id INTEGER PRIMARY KEY,
                url TEXT,
                title TEXT,
                content TEXT,
                metadata TEXT,
                scraped_at TIMESTAMP
            )
        ''')
        
        conn.execute('''
            CREATE TABLE api_data (
                id INTEGER PRIMARY KEY,
                source TEXT,
                endpoint TEXT,
                data TEXT,
                fetched_at TIMESTAMP
            )
        ''')
        
        conn.execute('''
            CREATE TABLE analysis_results (
                id INTEGER PRIMARY KEY,
                analysis_type TEXT,
                input_data TEXT,
                results TEXT,
                created_at TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()

    async def smart_web_extractor(
        self, 
        url: str, 
        extract_type: str = "comprehensive",
        follow_links: bool = False,
        max_depth: int = 1
    ) -> Dict[str, Any]:
        """
        Intelligent web data extraction with content analysis.
        
        Args:
            url: Target URL to scrape
            extract_type: Type of extraction (comprehensive, text_only, structured, tables)
            follow_links: Whether to follow internal links
            max_depth: Maximum depth for link following
            
        Returns:
            Comprehensive extraction results with metadata and analysis
        """
        try:
            results = {
                "url": url,
                "extract_type": extract_type,
                "timestamp": datetime.now().isoformat(),
                "content": {},
                "metadata": {},
                "analysis": {},
                "links": []
            }
            
            # Fetch main page
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=30) as response:
                    if response.status != 200:
                        raise ValueError(f"HTTP {response.status}: Failed to fetch {url}")
                    
                    content = await response.text()
                    content_type = response.headers.get('content-type', '')
                    
            soup = BeautifulSoup(content, 'html.parser')
            
            # Extract based on type
            if extract_type == "comprehensive":
                results["content"] = await self._extract_comprehensive(soup)
            elif extract_type == "text_only":
                results["content"]["text"] = soup.get_text(strip=True)
            elif extract_type == "structured":
                results["content"] = await self._extract_structured(soup)
            elif extract_type == "tables":
                results["content"] = await self._extract_tables(soup)
            
            # Extract metadata
            results["metadata"] = {
                "title": soup.title.string if soup.title else None,
                "description": self._get_meta_content(soup, "description"),
                "keywords": self._get_meta_content(soup, "keywords"),
                "author": self._get_meta_content(soup, "author"),
                "content_type": content_type,
                "content_length": len(content),
                "links_count": len(soup.find_all('a')),
                "images_count": len(soup.find_all('img')),
                "forms_count": len(soup.find_all('form'))
            }
            
            # Perform content analysis
            results["analysis"] = await self._analyze_content(results["content"])
            
            # Extract and optionally follow links
            if follow_links and max_depth > 0:
                links = [urljoin(url, link.get('href', '')) 
                        for link in soup.find_all('a', href=True)]
                internal_links = [link for link in links 
                                if urlparse(link).netloc == urlparse(url).netloc]
                
                results["links"] = internal_links[:10]  # Limit to 10 links
                
                # Recursively scrape internal links
                if max_depth > 1:
                    for link_url in internal_links[:5]:  # Limit to 5 for performance
                        try:
                            sub_result = await self.smart_web_extractor(
                                link_url, extract_type, False, max_depth - 1
                            )
                            results.setdefault("sub_pages", []).append(sub_result)
                        except Exception as e:
                            self.logger.warning(f"Failed to scrape {link_url}: {e}")
            
            # Store in database
            self._store_scraped_data(results)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Web extraction failed: {e}")
            return {
                "error": str(e),
                "url": url,
                "timestamp": datetime.now().isoformat()
            }

    async def multi_source_aggregator(
        self,
        sources: List[Dict[str, Any]],
        merge_strategy: str = "union",
        deduplicate: bool = True
    ) -> Dict[str, Any]:
        """
        Aggregate data from multiple sources (APIs, files, databases).
        
        Args:
            sources: List of source configurations
            merge_strategy: How to merge data (union, intersection, custom)
            deduplicate: Whether to remove duplicates
            
        Returns:
            Aggregated and processed data with analysis
        """
        try:
            results = {
                "sources": sources,
                "merge_strategy": merge_strategy,
                "timestamp": datetime.now().isoformat(),
                "aggregated_data": [],
                "source_stats": {},
                "analysis": {}
            }
            
            all_data = []
            
            # Fetch data from each source
            for i, source in enumerate(sources):
                source_id = f"source_{i}"
                source_data = []
                
                try:
                    if source["type"] == "api":
                        source_data = await self._fetch_api_data(source)
                    elif source["type"] == "csv":
                        source_data = await self._fetch_csv_data(source)
                    elif source["type"] == "json":
                        source_data = await self._fetch_json_data(source)
                    elif source["type"] == "database":
                        source_data = await self._fetch_db_data(source)
                    
                    # Add source metadata
                    for item in source_data:
                        item["_source"] = source_id
                        item["_source_name"] = source.get("name", source_id)
                    
                    all_data.extend(source_data)
                    
                    results["source_stats"][source_id] = {
                        "name": source.get("name", source_id),
                        "type": source["type"],
                        "records_count": len(source_data),
                        "fields": list(source_data[0].keys()) if source_data else []
                    }
                    
                except Exception as e:
                    self.logger.error(f"Failed to fetch from source {source_id}: {e}")
                    results["source_stats"][source_id] = {
                        "error": str(e),
                        "type": source["type"]
                    }
            
            # Apply merge strategy
            if merge_strategy == "union":
                results["aggregated_data"] = all_data
            elif merge_strategy == "intersection":
                results["aggregated_data"] = await self._intersect_data(all_data)
            else:
                results["aggregated_data"] = all_data
            
            # Deduplicate if requested
            if deduplicate:
                results["aggregated_data"] = await self._deduplicate_data(
                    results["aggregated_data"]
                )
            
            # Analyze aggregated data
            results["analysis"] = await self._analyze_aggregated_data(
                results["aggregated_data"]
            )
            
            # Store in database
            self._store_api_data("multi_source", "aggregated", results)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Multi-source aggregation failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def intelligent_data_profiler(
        self,
        data: Union[List[Dict], str],
        profile_depth: str = "comprehensive",
        generate_recommendations: bool = True
    ) -> Dict[str, Any]:
        """
        Deep data profiling with intelligent insights and recommendations.
        
        Args:
            data: Data to profile (list of dicts or JSON string)
            profile_depth: Depth of profiling (basic, standard, comprehensive)
            generate_recommendations: Whether to generate improvement recommendations
            
        Returns:
            Comprehensive data profile with insights and recommendations
        """
        try:
            # Parse data if string
            if isinstance(data, str):
                data = json.loads(data)
            
            if not isinstance(data, list):
                raise ValueError("Data must be a list of dictionaries")
            
            results = {
                "timestamp": datetime.now().isoformat(),
                "profile_depth": profile_depth,
                "data_overview": {},
                "field_profiles": {},
                "data_quality": {},
                "insights": {},
                "recommendations": []
            }
            
            # Basic data overview
            results["data_overview"] = {
                "total_records": len(data),
                "total_fields": len(data[0].keys()) if data else 0,
                "memory_usage_mb": len(json.dumps(data).encode()) / (1024 * 1024),
                "field_names": list(data[0].keys()) if data else []
            }
            
            # Field-level profiling
            for field in results["data_overview"]["field_names"]:
                field_data = [record.get(field) for record in data]
                results["field_profiles"][field] = await self._profile_field(
                    field, field_data, profile_depth
                )
            
            # Data quality assessment
            results["data_quality"] = await self._assess_data_quality(data)
            
            # Generate insights
            results["insights"] = await self._generate_insights(results)
            
            # Generate recommendations
            if generate_recommendations:
                results["recommendations"] = await self._generate_recommendations(results)
            
            # Store analysis
            self._store_analysis_result("data_profiling", data, results)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Data profiling failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def automated_report_generator(
        self,
        data_sources: List[str],
        report_type: str = "executive_summary",
        include_visualizations: bool = True,
        export_format: str = "html"
    ) -> Dict[str, Any]:
        """
        Generate comprehensive automated reports from multiple data sources.
        
        Args:
            data_sources: List of data source identifiers or data
            report_type: Type of report (executive_summary, detailed, technical)
            include_visualizations: Whether to include charts and graphs
            export_format: Export format (html, pdf, json, markdown)
            
        Returns:
            Generated report with content and metadata
        """
        try:
            results = {
                "timestamp": datetime.now().isoformat(),
                "report_type": report_type,
                "data_sources": data_sources,
                "export_format": export_format,
                "report_content": {},
                "metadata": {}
            }
            
            # Collect data from sources
            collected_data = []
            for source in data_sources:
                try:
                    # Try to retrieve from database first
                    source_data = self._retrieve_data_from_db(source)
                    if source_data:
                        collected_data.extend(source_data)
                except Exception as e:
                    self.logger.warning(f"Could not retrieve data from {source}: {e}")
            
            if not collected_data:
                raise ValueError("No data could be collected from the specified sources")
            
            # Generate report based on type
            if report_type == "executive_summary":
                results["report_content"] = await self._generate_executive_summary(collected_data)
            elif report_type == "detailed":
                results["report_content"] = await self._generate_detailed_report(collected_data)
            elif report_type == "technical":
                results["report_content"] = await self._generate_technical_report(collected_data)
            
            # Add visualizations if requested
            if include_visualizations:
                results["report_content"]["visualizations"] = await self._generate_visualizations(
                    collected_data
                )
            
            # Format report based on export format
            if export_format == "html":
                results["formatted_report"] = self._format_as_html(results["report_content"])
            elif export_format == "markdown":
                results["formatted_report"] = self._format_as_markdown(results["report_content"])
            elif export_format == "json":
                results["formatted_report"] = json.dumps(results["report_content"], indent=2)
            
            # Generate metadata
            results["metadata"] = {
                "generation_time": datetime.now().isoformat(),
                "data_points_analyzed": len(collected_data),
                "sections_generated": len(results["report_content"]),
                "estimated_reading_time_minutes": max(1, len(str(results["report_content"])) // 1000)
            }
            
            return results
            
        except Exception as e:
            self.logger.error(f"Report generation failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    # Helper methods (abbreviated for space)
    async def _extract_comprehensive(self, soup) -> Dict[str, Any]:
        """Extract comprehensive content from BeautifulSoup object."""
        return {
            "text": soup.get_text(strip=True),
            "headings": [h.get_text(strip=True) for h in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])],
            "paragraphs": [p.get_text(strip=True) for p in soup.find_all('p')],
            "lists": [li.get_text(strip=True) for li in soup.find_all('li')],
            "links": [{"text": a.get_text(strip=True), "href": a.get('href')} for a in soup.find_all('a', href=True)],
            "images": [{"alt": img.get('alt', ''), "src": img.get('src')} for img in soup.find_all('img')]
        }

    async def _extract_structured(self, soup) -> Dict[str, Any]:
        """Extract structured data from BeautifulSoup object."""
        return {
            "schema_org": self._extract_schema_org(soup),
            "open_graph": self._extract_open_graph(soup),
            "twitter_cards": self._extract_twitter_cards(soup),
            "json_ld": self._extract_json_ld(soup)
        }

    async def _extract_tables(self, soup) -> List[Dict[str, Any]]:
        """Extract table data from BeautifulSoup object."""
        tables = []
        for table in soup.find_all('table'):
            table_data = {
                "headers": [],
                "rows": []
            }
            
            # Extract headers
            header_row = table.find('tr')
            if header_row:
                table_data["headers"] = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
            
            # Extract rows
            for row in table.find_all('tr')[1:]:  # Skip header row
                row_data = [td.get_text(strip=True) for td in row.find_all(['td', 'th'])]
                table_data["rows"].append(row_data)
            
            tables.append(table_data)
        
        return tables

    def _get_meta_content(self, soup, name: str) -> Optional[str]:
        """Extract meta tag content by name."""
        meta = soup.find('meta', attrs={'name': name}) or soup.find('meta', attrs={'property': name})
        return meta.get('content') if meta else None

    async def _analyze_content(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze extracted content for insights."""
        return {
            "text_length": len(content.get("text", "")),
            "word_count": len(content.get("text", "").split()),
            "heading_count": len(content.get("headings", [])),
            "paragraph_count": len(content.get("paragraphs", [])),
            "link_count": len(content.get("links", [])),
            "image_count": len(content.get("images", []))
        }

    async def _fetch_api_data(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Fetch data from API source."""
        url = source["url"]
        headers = source.get("headers", {})
        params = source.get("params", {})
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, params=params) as response:
                data = await response.json()
                
                # Handle different API response structures
                if isinstance(data, list):
                    return data
                elif isinstance(data, dict):
                    # Common patterns for API responses
                    for key in ['data', 'results', 'items', 'records']:
                        if key in data and isinstance(data[key], list):
                            return data[key]
                    # If no common pattern, wrap in list
                    return [data]
                else:
                    return [{"value": data}]

    async def _fetch_csv_data(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Fetch data from CSV source."""
        if "url" in source:
            df = pd.read_csv(source["url"])
        elif "file_path" in source:
            df = pd.read_csv(source["file_path"])
        else:
            raise ValueError("CSV source must have 'url' or 'file_path'")
        
        return df.to_dict('records')

    async def _fetch_json_data(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Fetch data from JSON source."""
        if "url" in source:
            async with aiohttp.ClientSession() as session:
                async with session.get(source["url"]) as response:
                    data = await response.json()
        elif "file_path" in source:
            with open(source["file_path"]) as f:
                data = json.load(f)
        else:
            raise ValueError("JSON source must have 'url' or 'file_path'")
        
        return data if isinstance(data, list) else [data]

    def _store_scraped_data(self, data: Dict[str, Any]):
        """Store scraped data in database."""
        conn = sqlite3.connect(self.temp_db.name)
        conn.execute('''
            INSERT INTO scraped_data (url, title, content, metadata, scraped_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            data["url"],
            data.get("metadata", {}).get("title"),
            json.dumps(data["content"]),
            json.dumps(data["metadata"]),
            datetime.now().isoformat()
        ))
        conn.commit()
        conn.close()

    def _store_api_data(self, source: str, endpoint: str, data: Dict[str, Any]):
        """Store API data in database."""
        conn = sqlite3.connect(self.temp_db.name)
        conn.execute('''
            INSERT INTO api_data (source, endpoint, data, fetched_at)
            VALUES (?, ?, ?, ?)
        ''', (source, endpoint, json.dumps(data), datetime.now().isoformat()))
        conn.commit()
        conn.close()

    def _store_analysis_result(self, analysis_type: str, input_data: Any, results: Dict[str, Any]):
        """Store analysis results in database."""
        conn = sqlite3.connect(self.temp_db.name)
        conn.execute('''
            INSERT INTO analysis_results (analysis_type, input_data, results, created_at)
            VALUES (?, ?, ?, ?)
        ''', (
            analysis_type,
            json.dumps(input_data) if not isinstance(input_data, str) else input_data,
            json.dumps(results),
            datetime.now().isoformat()
        ))
        conn.commit()
        conn.close()


async def main():
    """Main function to run as MCP server."""
    server = DataIntelligenceServer()
    
    # Server info
    info = {
        "name": "Data Intelligence Server",
        "version": "2.0.0",
        "description": "Advanced data intelligence and processing server"
    }
    
    # Tool definitions
    tools = [
        {
            "name": "smart_web_extractor",
            "description": "Intelligent web data extraction with content analysis",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Target URL to scrape"},
                    "extract_type": {
                        "type": "string", 
                        "enum": ["comprehensive", "text_only", "structured", "tables"],
                        "default": "comprehensive"
                    },
                    "follow_links": {"type": "boolean", "default": False},
                    "max_depth": {"type": "integer", "minimum": 1, "maximum": 3, "default": 1}
                },
                "required": ["url"]
            }
        },
        {
            "name": "multi_source_aggregator",
            "description": "Aggregate data from multiple sources with intelligent merging",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "sources": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "type": {"type": "string", "enum": ["api", "csv", "json", "database"]},
                                "name": {"type": "string"},
                                "url": {"type": "string"},
                                "file_path": {"type": "string"},
                                "headers": {"type": "object"},
                                "params": {"type": "object"}
                            },
                            "required": ["type"]
                        }
                    },
                    "merge_strategy": {
                        "type": "string",
                        "enum": ["union", "intersection", "custom"],
                        "default": "union"
                    },
                    "deduplicate": {"type": "boolean", "default": True}
                },
                "required": ["sources"]
            }
        },
        {
            "name": "intelligent_data_profiler",
            "description": "Deep data profiling with intelligent insights and recommendations",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "data": {
                        "oneOf": [
                            {"type": "array"},
                            {"type": "string"}
                        ],
                        "description": "Data to profile (list of dicts or JSON string)"
                    },
                    "profile_depth": {
                        "type": "string",
                        "enum": ["basic", "standard", "comprehensive"],
                        "default": "comprehensive"
                    },
                    "generate_recommendations": {"type": "boolean", "default": True}
                },
                "required": ["data"]
            }
        },
        {
            "name": "automated_report_generator",
            "description": "Generate comprehensive automated reports from multiple data sources",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "data_sources": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of data source identifiers"
                    },
                    "report_type": {
                        "type": "string",
                        "enum": ["executive_summary", "detailed", "technical"],
                        "default": "executive_summary"
                    },
                    "include_visualizations": {"type": "boolean", "default": True},
                    "export_format": {
                        "type": "string",
                        "enum": ["html", "pdf", "json", "markdown"],
                        "default": "html"
                    }
                },
                "required": ["data_sources"]
            }
        }
    ]
    
    print(json.dumps({
        "jsonrpc": "2.0",
        "result": {
            "server": info,
            "tools": tools
        }
    }))


if __name__ == "__main__":
    asyncio.run(main())
