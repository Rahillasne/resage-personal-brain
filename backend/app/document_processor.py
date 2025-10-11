import fitz  # PyMuPDF
import requests
from bs4 import BeautifulSoup
import hashlib
from datetime import datetime
from typing import List, Dict, Any
import aiofiles
import os
from urllib.parse import urlparse
import re

from .models import Document

class DocumentProcessor:
    def __init__(self):
        self.supported_types = {
            'application/pdf': self._process_pdf,
            'text/plain': self._process_text,
            'text/html': self._process_html,
            'text/markdown': self._process_markdown
        }
    
    async def process_file(self, filename: str, content: bytes, content_type: str) -> Document:
        """Process uploaded file based on content type"""
        try:
            if content_type in self.supported_types:
                processor = self.supported_types[content_type]
                title, text_content = await processor(content)
            else:
                # Try to process as text
                title, text_content = await self._process_text(content)
            
            # Generate document ID
            doc_id = hashlib.md5(f"{filename}_{datetime.now()}".encode()).hexdigest()
            
            # Split into chunks for better retrieval
            chunks = self._split_into_chunks(text_content)
            
            return Document(
                id=doc_id,
                title=title or filename,
                content=text_content,
                source=filename,
                source_type=self._get_source_type(content_type),
                metadata={
                    "filename": filename,
                    "content_type": content_type,
                    "size": len(content),
                    "chunk_count": len(chunks)
                },
                created_at=datetime.now(),
                chunks=chunks
            )
            
        except Exception as e:
            raise Exception(f"Failed to process file {filename}: {str(e)}")
    
    async def process_url(self, url: str) -> Document:
        """Process web URL and extract content"""
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract title
            title = soup.find('title')
            title_text = title.get_text().strip() if title else urlparse(url).netloc
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Extract main content
            main_content = soup.find('main') or soup.find('article') or soup.find('div', class_='content')
            if main_content:
                text_content = main_content.get_text()
            else:
                text_content = soup.get_text()
            
            # Clean up text
            text_content = self._clean_text(text_content)
            
            # Generate document ID
            doc_id = hashlib.md5(f"{url}_{datetime.now()}".encode()).hexdigest()
            
            # Split into chunks
            chunks = self._split_into_chunks(text_content)
            
            return Document(
                id=doc_id,
                title=title_text,
                content=text_content,
                source=url,
                source_type="url",
                metadata={
                    "url": url,
                    "domain": urlparse(url).netloc,
                    "content_length": len(text_content)
                },
                created_at=datetime.now(),
                chunks=chunks
            )
            
        except Exception as e:
            raise Exception(f"Failed to process URL {url}: {str(e)}")
    
    async def _process_pdf(self, content: bytes) -> tuple[str, str]:
        """Extract text from PDF"""
        doc = fitz.open(stream=content, filetype="pdf")
        text_content = ""
        
        for page_num in range(doc.page_count):
            page = doc[page_num]
            text_content += page.get_text()
        
        doc.close()
        
        # Try to extract title from first page
        title = None
        if text_content:
            first_line = text_content.split('\n')[0].strip()
            if len(first_line) < 100:  # Reasonable title length
                title = first_line
        
        return title, text_content
    
    async def _process_text(self, content: bytes) -> tuple[str, str]:
        """Process plain text content"""
        text_content = content.decode('utf-8', errors='ignore')
        
        # Extract title from first line if it looks like a title
        lines = text_content.split('\n')
        title = None
        if lines and len(lines[0].strip()) < 100:
            title = lines[0].strip()
        
        return title, text_content
    
    async def _process_html(self, content: bytes) -> tuple[str, str]:
        """Process HTML content"""
        soup = BeautifulSoup(content, 'html.parser')
        
        # Extract title
        title_tag = soup.find('title')
        title = title_tag.get_text().strip() if title_tag else None
        
        # Extract text content
        for script in soup(["script", "style"]):
            script.decompose()
        
        text_content = soup.get_text()
        text_content = self._clean_text(text_content)
        
        return title, text_content
    
    async def _process_markdown(self, content: bytes) -> tuple[str, str]:
        """Process Markdown content"""
        text_content = content.decode('utf-8', errors='ignore')
        
        # Extract title from first heading
        lines = text_content.split('\n')
        title = None
        for line in lines:
            if line.startswith('# '):
                title = line[2:].strip()
                break
        
        return title, text_content
    
    def _get_source_type(self, content_type: str) -> str:
        """Map content type to source type"""
        if 'pdf' in content_type:
            return 'pdf'
        elif 'html' in content_type:
            return 'html'
        elif 'text' in content_type:
            return 'text'
        else:
            return 'unknown'
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text content"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)]', '', text)
        
        return text.strip()
    
    def _split_into_chunks(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into overlapping chunks for better retrieval"""
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence endings within the last 100 characters
                search_start = max(start + chunk_size - 100, start)
                sentence_end = text.rfind('.', search_start, end)
                if sentence_end > start:
                    end = sentence_end + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
            if start >= len(text):
                break
        
        return chunks
