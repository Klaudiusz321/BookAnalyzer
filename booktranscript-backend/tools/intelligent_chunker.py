#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Intelligent Book Chunker - Advanced chunking strategy that preserves semantic coherence
Designed to improve topic consistency and reduce information loss during chunking.
"""

import re
import numpy as np
from typing import List, Dict, Tuple, Optional, NamedTuple
from dataclasses import dataclass
from collections import defaultdict
from pathlib import Path

# Import your existing components
try:
    from workers.vectorize import TextVectorizer, VectorizeConfig
    from tools.book_quality_enhancer import BookQualityEnhancer, QualityConfig
except ImportError:
    # Fallback for standalone usage
    TextVectorizer = None
    BookQualityEnhancer = None

@dataclass
class ChunkingConfig:
    """Configuration for intelligent chunking"""
    min_chunk_size: int = 800
    max_chunk_size: int = 1800
    target_chunk_size: int = 1200
    overlap_ratio: float = 0.15
    semantic_threshold: float = 0.65
    preserve_structure: bool = True
    structure_importance_weight: float = 0.3
    content_type_consistency: bool = True

class BookSection(NamedTuple):
    """Represents a book section with metadata"""
    title: str
    content: str
    section_type: str  # 'chapter', 'heading', 'paragraph', 'code', 'formula'
    level: int  # hierarchical level (0=chapter, 1=section, 2=subsection, etc.)
    start_pos: int
    end_pos: int

class SemanticChunk(NamedTuple):
    """Represents a semantically coherent chunk"""
    text: str
    sections: List[BookSection]
    chunk_type: str  # 'prose', 'code', 'mixed'
    coherence_score: float
    topic_keywords: List[str]
    start_page: Optional[int] = None
    end_page: Optional[int] = None

class IntelligentBookChunker:
    """Advanced chunking system that preserves semantic coherence and book structure"""
    
    def __init__(self, config: Optional[ChunkingConfig] = None):
        self.config = config or ChunkingConfig()
        self.vectorizer = None
        self.quality_enhancer = None
        
        # Initialize components if available
        if TextVectorizer:
            self.vectorizer = TextVectorizer(VectorizeConfig(mode="e5", normalize=True))
        
        if BookQualityEnhancer:
            self.quality_enhancer = BookQualityEnhancer(QualityConfig())
        
        # Book structure patterns
        self.chapter_patterns = [
            re.compile(r'^(Chapter|CHAPTER)\s+(\d+|[IVXLCDM]+)[\s:.]*(.*)$', re.MULTILINE),
            re.compile(r'^(\d+\.?\s+)(.+)$', re.MULTILINE),
            re.compile(r'^([IVXLCDM]+\.?\s+)(.+)$', re.MULTILINE)
        ]
        
        self.heading_patterns = [
            re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE),  # Markdown headers
            re.compile(r'^([A-Z][A-Z\s]{5,50})$', re.MULTILINE),  # ALL CAPS headings
            re.compile(r'^(\d+\.\d+\.?\s+)(.+)$', re.MULTILINE),  # Numbered sections
        ]
        
        self.code_patterns = [
            re.compile(r'```[\s\S]*?```', re.MULTILINE),  # Code blocks
            re.compile(r'`[^`\n]+`', re.MULTILINE),       # Inline code
            re.compile(r'^\s{4,}[^\s].*$', re.MULTILINE), # Indented code
        ]
        
        self.formula_patterns = [
            re.compile(r'\$\$[\s\S]*?\$\$', re.MULTILINE),  # Block formulas
            re.compile(r'\$[^$\n]+\$', re.MULTILINE),       # Inline formulas
            re.compile(r'\\begin\{[^}]+\}[\s\S]*?\\end\{[^}]+\}', re.MULTILINE)  # LaTeX
        ]
    
    def analyze_book_structure(self, text: str) -> List[BookSection]:
        """Analyze and extract book structure"""
        sections = []
        lines = text.split('\n')
        current_pos = 0
        
        for i, line in enumerate(lines):
            line_start = current_pos
            line_end = current_pos + len(line) + 1  # +1 for newline
            current_pos = line_end
            
            stripped_line = line.strip()
            if not stripped_line:
                continue
            
            # Check for chapters
            section = self._detect_chapter(stripped_line, line_start, line_end)
            if section:
                sections.append(section)
                continue
            
            # Check for headings
            section = self._detect_heading(stripped_line, line_start, line_end)
            if section:
                sections.append(section)
                continue
            
            # Check for code blocks
            section = self._detect_code_section(stripped_line, line_start, line_end)
            if section:
                sections.append(section)
                continue
            
            # Check for formulas
            section = self._detect_formula_section(stripped_line, line_start, line_end)
            if section:
                sections.append(section)
                continue
        
        # Add paragraph sections for remaining content
        sections = self._fill_paragraph_sections(text, sections)
        
        return sorted(sections, key=lambda x: x.start_pos)
    
    def _detect_chapter(self, line: str, start_pos: int, end_pos: int) -> Optional[BookSection]:
        """Detect chapter headings"""
        for pattern in self.chapter_patterns:
            match = pattern.match(line)
            if match:
                return BookSection(
                    title=line,
                    content=line,
                    section_type='chapter',
                    level=0,
                    start_pos=start_pos,
                    end_pos=end_pos
                )
        return None
    
    def _detect_heading(self, line: str, start_pos: int, end_pos: int) -> Optional[BookSection]:
        """Detect section headings"""
        for pattern in self.heading_patterns:
            match = pattern.match(line)
            if match:
                # Determine heading level
                level = 1
                if match.groups()[0].startswith('#'):
                    level = len(match.groups()[0])
                elif match.groups()[0].count('.') > 0:
                    level = match.groups()[0].count('.') + 1
                
                return BookSection(
                    title=line,
                    content=line,
                    section_type='heading',
                    level=level,
                    start_pos=start_pos,
                    end_pos=end_pos
                )
        return None
    
    def _detect_code_section(self, line: str, start_pos: int, end_pos: int) -> Optional[BookSection]:
        """Detect code sections"""
        for pattern in self.code_patterns:
            if pattern.search(line):
                return BookSection(
                    title=f"Code: {line[:50]}...",
                    content=line,
                    section_type='code',
                    level=2,
                    start_pos=start_pos,
                    end_pos=end_pos
                )
        return None
    
    def _detect_formula_section(self, line: str, start_pos: int, end_pos: int) -> Optional[BookSection]:
        """Detect formula sections"""
        for pattern in self.formula_patterns:
            if pattern.search(line):
                return BookSection(
                    title=f"Formula: {line[:30]}...",
                    content=line,
                    section_type='formula',
                    level=2,
                    start_pos=start_pos,
                    end_pos=end_pos
                )
        return None
    
    def _fill_paragraph_sections(self, text: str, existing_sections: List[BookSection]) -> List[BookSection]:
        """Fill gaps with paragraph sections"""
        all_sections = list(existing_sections)
        last_end = 0
        
        for section in sorted(existing_sections, key=lambda x: x.start_pos):
            if section.start_pos > last_end:
                # There's a gap - fill it with paragraph content
                gap_content = text[last_end:section.start_pos].strip()
                if gap_content:
                    all_sections.append(BookSection(
                        title="Paragraph content",
                        content=gap_content,
                        section_type='paragraph',
                        level=3,
                        start_pos=last_end,
                        end_pos=section.start_pos
                    ))
            last_end = section.end_pos
        
        # Handle any remaining content at the end
        if last_end < len(text):
            remaining_content = text[last_end:].strip()
            if remaining_content:
                all_sections.append(BookSection(
                    title="Paragraph content",
                    content=remaining_content,
                    section_type='paragraph',
                    level=3,
                    start_pos=last_end,
                    end_pos=len(text)
                ))
        
        return all_sections
    
    def calculate_semantic_coherence(self, sections: List[BookSection]) -> float:
        """Calculate semantic coherence score for a group of sections"""
        if len(sections) <= 1:
            return 1.0
        
        if not self.vectorizer:
            # Fallback: use simple text similarity
            return self._simple_coherence_score(sections)
        
        # Extract text content
        texts = [section.content for section in sections if section.content.strip()]
        if len(texts) <= 1:
            return 1.0
        
        try:
            # Vectorize sections
            embeddings = self.vectorizer.vectorize_sentences(texts)
            vectors = np.array([emb["embedding"] for emb in embeddings])
            
            # Calculate pairwise similarities
            similarities = []
            for i in range(len(vectors)):
                for j in range(i + 1, len(vectors)):
                    sim = np.dot(vectors[i], vectors[j])
                    similarities.append(sim)
            
            return float(np.mean(similarities)) if similarities else 0.0
        
        except Exception:
            return self._simple_coherence_score(sections)
    
    def _simple_coherence_score(self, sections: List[BookSection]) -> float:
        """Fallback coherence calculation using text overlap"""
        if len(sections) <= 1:
            return 1.0
        
        # Calculate word overlap between consecutive sections
        overlaps = []
        for i in range(len(sections) - 1):
            words1 = set(sections[i].content.lower().split())
            words2 = set(sections[i + 1].content.lower().split())
            
            if not words1 or not words2:
                overlaps.append(0.0)
                continue
            
            overlap = len(words1 & words2) / len(words1 | words2)
            overlaps.append(overlap)
        
        return float(np.mean(overlaps)) if overlaps else 0.0
    
    def create_semantic_chunks(self, sections: List[BookSection]) -> List[SemanticChunk]:
        """Create semantically coherent chunks from book sections"""
        chunks = []
        current_chunk_sections = []
        current_chunk_size = 0
        
        for section in sections:
            section_size = len(section.content)
            
            # Check if adding this section would exceed max size
            if (current_chunk_size + section_size > self.config.max_chunk_size and 
                current_chunk_sections):
                # Create chunk from current sections
                chunk = self._create_chunk_from_sections(current_chunk_sections)
                if chunk:
                    chunks.append(chunk)
                
                current_chunk_sections = [section]
                current_chunk_size = section_size
            else:
                current_chunk_sections.append(section)
                current_chunk_size += section_size
                
                # Check if we've reached target size with good coherence
                if (current_chunk_size >= self.config.target_chunk_size and
                    self._is_good_chunk_boundary(current_chunk_sections, section)):
                    chunk = self._create_chunk_from_sections(current_chunk_sections)
                    if chunk:
                        chunks.append(chunk)
                    
                    current_chunk_sections = []
                    current_chunk_size = 0
        
        # Handle remaining sections
        if current_chunk_sections:
            chunk = self._create_chunk_from_sections(current_chunk_sections)
            if chunk:
                chunks.append(chunk)
        
        return chunks
    
    def _create_chunk_from_sections(self, sections: List[BookSection]) -> Optional[SemanticChunk]:
        """Create a semantic chunk from a list of sections"""
        if not sections:
            return None
        
        # Combine section content
        combined_text = '\n'.join(section.content for section in sections)
        
        # Apply quality enhancement if available
        if self.quality_enhancer:
            enhanced_result = self.quality_enhancer.process_book_chunk(combined_text)
            final_text = enhanced_result['enhanced_text']
        else:
            final_text = combined_text
        
        # Determine chunk type
        chunk_type = self._determine_chunk_type(sections)
        
        # Calculate coherence score
        coherence_score = self.calculate_semantic_coherence(sections)
        
        # Extract topic keywords
        topic_keywords = self._extract_topic_keywords(final_text)
        
        return SemanticChunk(
            text=final_text,
            sections=sections,
            chunk_type=chunk_type,
            coherence_score=coherence_score,
            topic_keywords=topic_keywords
        )
    
    def _determine_chunk_type(self, sections: List[BookSection]) -> str:
        """Determine the primary content type of a chunk"""
        type_counts = defaultdict(int)
        total_length = 0
        
        for section in sections:
            type_counts[section.section_type] += len(section.content)
            total_length += len(section.content)
        
        if total_length == 0:
            return 'mixed'
        
        # Find dominant type
        dominant_type = max(type_counts, key=type_counts.get)
        dominant_ratio = type_counts[dominant_type] / total_length
        
        # Map section types to chunk types
        type_mapping = {
            'code': 'code',
            'formula': 'code',
            'chapter': 'prose',
            'heading': 'prose',
            'paragraph': 'prose'
        }
        
        mapped_type = type_mapping.get(dominant_type, 'mixed')
        
        # If no clear dominance, mark as mixed
        if dominant_ratio < 0.6:
            return 'mixed'
        
        return mapped_type
    
    def _is_good_chunk_boundary(self, current_sections: List[BookSection], 
                               last_section: BookSection) -> bool:
        """Determine if this is a good place to break a chunk"""
        if not current_sections:
            return False
        
        # Check if we're at a natural boundary
        if last_section.section_type in ['chapter', 'heading']:
            return True
        
        # Check coherence
        coherence = self.calculate_semantic_coherence(current_sections)
        return coherence >= self.config.semantic_threshold
    
    def _extract_topic_keywords(self, text: str) -> List[str]:
        """Extract key topics/keywords from text"""
        if not text.strip():
            return []
        
        # Simple keyword extraction (can be enhanced with more sophisticated methods)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        word_freq = defaultdict(int)
        
        # Skip common stop words
        stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 
            'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 
            'him', 'his', 'how', 'man', 'new', 'now', 'old', 'see', 'two', 
            'way', 'who', 'boy', 'did', 'its', 'let', 'put', 'say', 'she', 
            'too', 'use'
        }
        
        for word in words:
            if word not in stop_words and len(word) > 3:
                word_freq[word] += 1
        
        # Return top keywords
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, freq in sorted_words[:10]]
    
    def chunk_book(self, text: str, book_metadata: Optional[Dict] = None) -> List[SemanticChunk]:
        """Main method to chunk a book into semantic chunks"""
        print(f"🔍 Starting intelligent book chunking...")
        print(f"📖 Text length: {len(text):,} characters")
        
        # Step 1: Analyze book structure
        print("📋 Analyzing book structure...")
        sections = self.analyze_book_structure(text)
        print(f"   Found {len(sections)} sections:")
        
        section_types = defaultdict(int)
        for section in sections:
            section_types[section.section_type] += 1
        
        for stype, count in section_types.items():
            print(f"   - {stype}: {count}")
        
        # Step 2: Create semantic chunks
        print("🧩 Creating semantic chunks...")
        chunks = self.create_semantic_chunks(sections)
        
        # Step 3: Report results
        print(f"✅ Created {len(chunks)} semantic chunks")
        
        total_coherence = sum(chunk.coherence_score for chunk in chunks)
        avg_coherence = total_coherence / len(chunks) if chunks else 0
        print(f"📊 Average coherence score: {avg_coherence:.3f}")
        
        chunk_types = defaultdict(int)
        for chunk in chunks:
            chunk_types[chunk.chunk_type] += 1
        
        for ctype, count in chunk_types.items():
            print(f"   - {ctype} chunks: {count}")
        
        return chunks

# Usage example
if __name__ == "__main__":
    # Example usage
    chunker = IntelligentBookChunker()
    
    sample_book_text = """
    Chapter 1: Introduction to Neural Networks
    
    Neural networks are computational systems inspired by biological neural networks.
    They consist of interconnected nodes that process information.
    
    ## 1.1 Basic Components
    
    A neural network has three main components:
    - Input layer
    - Hidden layers
    - Output layer
    
    ```python
    import numpy as np
    
    def sigmoid(x):
        return 1 / (1 + np.exp(-x))
    ```
    
    The activation function is crucial for neural network performance.
    
    Chapter 2: Training Neural Networks
    
    Training involves adjusting weights and biases to minimize error.
    This process is called backpropagation.
    """
    
    chunks = chunker.chunk_book(sample_book_text)
    
    print("\n" + "="*50)
    print("CHUNKING RESULTS:")
    print("="*50)
    
    for i, chunk in enumerate(chunks, 1):
        print(f"\nChunk {i}:")
        print(f"  Type: {chunk.chunk_type}")
        print(f"  Coherence: {chunk.coherence_score:.3f}")
        print(f"  Keywords: {', '.join(chunk.topic_keywords[:5])}")
        print(f"  Sections: {len(chunk.sections)}")
        print(f"  Text length: {len(chunk.text)} chars")
        print(f"  Preview: {chunk.text[:100]}...")