import sys, time, json, os
from pathlib import Path
from typing import Optional, Dict, List, Any, Literal
import numpy as np

# Add project root to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Core imports
from workers.pdf_procesor import PDFProcessor
from workers.keyword import AdaptiveKeywordExtractor
from workers.identify import DocumentStructureIdentifier
from workers.builder import Builder
from workers.vectorize import TextVectorizer, VectorizeConfig
from workers.cleaner import TextCleaner

# Enhanced imports
try:
    from tools.book_quality_enhancer import BookQualityEnhancer, QualityConfig
    from tools.intelligent_chunker import IntelligentBookChunker, ChunkingConfig
    from tools.performance_optimizer import PerformanceOptimizer, CacheConfig, BatchConfig
    from tools.adaptive_book_analyzer import analyze_book_automatically, BookCharacteristics
    HAS_ENHANCED_TOOLS = True
except ImportError:
    print("⚠️  Enhanced tools not found, using fallback processing")
    HAS_ENHANCED_TOOLS = False

# Evaluation imports
try:
    from evaluations.evalutaion import ComprehensiveEvaluator, EvaluationConfig
    HAS_EVALUATION = True
except ImportError:
    print("⚠️  Evaluation module not found")
    HAS_EVALUATION = False


class OptimizedEvaluationConfig:
    """Optimized evaluation configuration for books"""
    
    @staticmethod
    def create_book_optimized_config():
        """Create evaluation config optimized for book content"""
        if not HAS_EVALUATION:
            return None
            
        config = EvaluationConfig()
        
        # Adjust weights to be more forgiving for book content
        config.intrinsic_weight = 0.7  # Increased focus on intrinsic quality
        config.coherency_weight = 0.25  # Coherency is important for books
        config.grammaticality_weight = 0.15  # Slightly reduced (books can have informal language)
        config.non_redundancy_weight = 0.35  # Increased (major issue to fix)
        
        # Configure individual evaluators with book-friendly settings
        from evaluations.intrinsic.grammaticality import GrammaticalityConfig
        from evaluations.intrinsic.coherancy import CoherencyConfig
        from evaluations.intrinsic.non_redudancy import NonRedundancyConfig
        
        # More lenient grammaticality for books
        config.grammaticality_config = GrammaticalityConfig(
            min_sentence_length=8,      # Books can have shorter sentences
            max_sentence_length=60,     # Longer sentences are OK in books
            capitalization_weight=0.4,  # Increased weight (our main fix)
            punctuation_weight=0.25,
            sentence_structure_weight=0.35
        )
        
        # Better coherency detection for books
        config.coherency_config = CoherencyConfig(
            window_size=7,              # Larger window for book content
            coherence_threshold=0.3,    # Lower threshold for books
            min_sentence_length=50      # Reasonable for books
        )
        
        # Stricter non-redundancy (our main problem area)
        config.non_redundancy_config = NonRedundancyConfig(
            similarity_threshold=0.7,   # More sensitive to repetition
            ngram_sizes=[2, 3, 4],    
            min_sentence_length=40
        )
        
        return config


class EnhancedBookProcessor:
    """Enhanced book processing pipeline with quality improvements"""
    
    def __init__(self, use_enhanced_tools: bool = True):
        self.use_enhanced = use_enhanced_tools and HAS_ENHANCED_TOOLS
        
        # Initialize core components
        self.pdf_processor = PDFProcessor()
        self.keyword_extractor = AdaptiveKeywordExtractor()
        
        # Enhanced structure identifier with optimized config for books
        from workers.identify import IdentifyConfig
        identify_config = IdentifyConfig(
            running_top_k_lines=3,      # Look at more lines for headers
            running_min_freq=0.06,      # Lower threshold for running headers
            min_header_len=6,           # Shorter minimum for headers
            max_header_len=150,         # Longer maximum for book titles
            min_gap_chunks=3,           # Smaller gap requirement
            topic_window=8,             # Larger window for topic detection
            topic_mad_scale=0.9,        # More sensitive topic boundaries
            code_score_thr=0.6,         # Lower code threshold for mixed content
            semi_score_thr=0.4          # Better semi-code detection
        )
        self.structure_identifier = DocumentStructureIdentifier(identify_config)
        
        # Initialize vectorizer with potential optimization
        if self.use_enhanced:
            self.vectorizer = TextVectorizer(VectorizeConfig(mode="e5", normalize=True))
            # Create cached vectorization method
            self.cached_vectorize = None  # Will be set up when performance optimizer is ready
        else:
            self.vectorizer = TextVectorizer(VectorizeConfig(mode="e5", normalize=True))
        
        # Initialize enhanced components
        if self.use_enhanced:
            # Initialize performance optimizer with caching
            cache_config = CacheConfig(
                enable_disk_cache=True,
                enable_memory_cache=True,
                cache_dir="cache_enhanced",
                cache_ttl=86400,  # 24 hours
                auto_cleanup=True
            )
            
            batch_config = BatchConfig(
                batch_size=32,  # Good for text processing
                max_memory_usage=0.75,
                enable_gc=True,
                gc_threshold=50
            )
            
            self.performance_optimizer = PerformanceOptimizer(cache_config, batch_config)
            
            # Enable NumPy optimizations
            self.performance_optimizer.optimize_numpy_operations()
            
            # Set up cached vectorization
            self.cached_vectorize = self.performance_optimizer.create_cached_function(
                self.vectorizer.vectorize_sentences
            )
            
            self.quality_enhancer = BookQualityEnhancer(QualityConfig(
                target_capitalization_rate=0.85,
                max_similarity_threshold=0.72,  # Stricter redundancy control
                min_sentence_length=60,
                max_sentence_length=280
            ))
            
            self.intelligent_chunker = IntelligentBookChunker(ChunkingConfig(
                target_chunk_size=1200,
                semantic_threshold=0.68,
                preserve_structure=True
            ))
        else:
            self.performance_optimizer = None
            self.quality_enhancer = None
            self.intelligent_chunker = None
        
        # Initialize evaluation (will be configured adaptively later)
        self.base_eval_config = None
        if HAS_EVALUATION:
            self.base_eval_config = OptimizedEvaluationConfig.create_book_optimized_config()
            self.evaluator = None  # Will be created with adaptive config
        else:
            self.evaluator = None
    
    def extract_and_enhance_pages(self, pdf_path: str) -> List[Dict]:
        """Extract pages with quality enhancement"""
        print(f"📚 Extracting pages from: {Path(pdf_path).name}")
        
        # Extract pages with caching if available
        if self.use_enhanced and self.performance_optimizer:
            print("   Using cached PDF extraction...")
            # Create cached version of PDF extraction
            cached_extract = self.performance_optimizer.create_cached_function(
                self.pdf_processor.extract_pages
            )
            pages = cached_extract(pdf_path)
        else:
            pages = self.pdf_processor.extract_pages(pdf_path)
        if not pages:
            print("❌ No pages extracted")
            return []
        
        # Convert to chunks with enhanced processing
        chunks = []
        total_improvements = {
            'capitalization_fixed': 0,
            'low_quality_sentences_removed': 0,
            'redundant_sentences_removed': 0
        }
        
        # Track content types for analysis
        content_type_stats = {'prose': 0, 'code': 0, 'semi': 0}
        
        # Use batch processing if available for large books
        if self.use_enhanced and self.performance_optimizer and len(pages) > 100:
            print(f"   Using batch processing for {len(pages)} pages...")
            
            def process_page_batch(page_batch):
                batch_chunks = []
                for page in page_batch:
                    chunk = self._process_single_page(
                        page, Path(pdf_path).stem, total_improvements, content_type_stats
                    )
                    if chunk:
                        batch_chunks.append(chunk)
                return batch_chunks
            
            # Process in batches
            page_batches = [pages[i:i+32] for i in range(0, len(pages), 32)]
            for batch in page_batches:
                batch_chunks = process_page_batch(batch)
                chunks.extend(batch_chunks)
        else:
            # Process pages individually
            for page in pages:
                chunk = self._process_single_page(
                    page, Path(pdf_path).stem, total_improvements, content_type_stats
                )
                if chunk:
                    chunks.append(chunk)
        
        # Report quality improvements
        if any(total_improvements.values()):
            print("✨ Quality improvements applied:")
            for improvement, count in total_improvements.items():
                if count > 0:
                    print(f"   - {improvement.replace('_', ' ').title()}: {count} pages")
        
        # Report content type analysis
        print(f"📊 Content type distribution:")
        total_pages = sum(content_type_stats.values())
        for ctype, count in content_type_stats.items():
            percentage = (count / total_pages * 100) if total_pages > 0 else 0
            print(f"   - {ctype.title()}: {count} pages ({percentage:.1f}%)")
        
        print(f"✅ Processed {len(chunks)} page chunks")
        
        # Store stats for later use
        self._last_content_stats = content_type_stats
        
        return chunks
    
    def _process_single_page(self, page, doc_id: str, total_improvements: Dict, content_type_stats: Dict) -> Optional[Dict]:
        """Process a single page with quality enhancement"""
        raw_text = page.text or ""
        if not raw_text.strip():
            return None
        
        # Apply quality enhancement if available
        if self.use_enhanced and self.quality_enhancer:
            enhanced_result = self.quality_enhancer.process_book_chunk(raw_text)
            cleaned_text = enhanced_result['enhanced_text']
            
            # Track improvements
            for improvement in enhanced_result['improvements']:
                total_improvements[improvement] += 1
        else:
            # Fallback to basic cleaning
            cleaned_text = TextCleaner.compact_pdf_text(raw_text)
        
        # Enhanced content classification with detailed scoring
        ctype, score = self.structure_identifier.classify_chunk(cleaned_text)
        content_type_stats[ctype] += 1
        
        # Additional analysis: detect if it's likely a code chunk
        is_code_like = self.structure_identifier.is_code_chunk(cleaned_text)
        
        return {
            "doc_id": doc_id,
            "page_number": page.page_number,
            "text": cleaned_text,
            "content_type": ctype,
            "code_score": round(float(score), 3),
            "is_code_like": is_code_like,
            "raw_text_length": len(raw_text),
            "cleaned_text_length": len(cleaned_text)
        }
    
    def intelligent_chunking_workflow(self, chunks: List[Dict]) -> List[Dict]:
        """Apply intelligent chunking if available"""
        if not self.use_enhanced or not self.intelligent_chunker:
            return chunks
        
        print("🧩 Applying intelligent semantic chunking...")
        
        # Combine all text for analysis
        full_text = '\n'.join(chunk.get('text', '') for chunk in chunks)
        
        # Create semantic chunks
        semantic_chunks = self.intelligent_chunker.chunk_book(full_text)
        
        # Convert back to standard chunk format
        enhanced_chunks = []
        for i, sem_chunk in enumerate(semantic_chunks):
            enhanced_chunks.append({
                "doc_id": chunks[0].get("doc_id", "unknown"),
                "page_number": f"semantic_{i+1}",
                "text": sem_chunk.text,
                "content_type": sem_chunk.chunk_type,
                "code_score": 0.0,
                "coherence_score": sem_chunk.coherence_score,
                "topic_keywords": sem_chunk.topic_keywords
            })
        
        print(f"🔄 Chunking: {len(chunks)} pages → {len(enhanced_chunks)} semantic chunks")
        return enhanced_chunks
    
    def enhanced_summary_generation(self, chunks: List[Dict], keywords: List[str], 
                                  query: Optional[str] = None) -> Dict[str, Any]:
        """Generate summaries with enhanced processing"""
        print("📝 Generating enhanced summaries...")
        
        # Extract best sentences with improved parameters
        chunks = Builder.build_page_sentences(
            chunks=chunks,
            keywords=keywords[:100],
            vec=self.vectorizer,
            query=query,
            kw_weight=0.15,      # Increased keyword importance
            topk_shortlist=15,   # More candidates
        )
        
        # Enhanced section identification with detailed analysis
        print("📋 Analyzing document structure with enhanced identifier...")
        
        # Use the sophisticated structure identifier with optimized parameters
        sections = self.structure_identifier.split(
            chunks, 
            window=8,           # Larger topic window for books
            min_gap_chunks=3,   # Smaller gap for more precise sectioning
            min_section_chunks=2  # Allow smaller sections for detailed analysis
        )
        
        # Analyze section quality and structure
        print(f"📑 Document structure analysis:")
        section_types = {}
        avg_coherence_scores = []
        
        for i, section in enumerate(sections):
            section_kind = section.get('kind', 'unknown')
            section_types[section_kind] = section_types.get(section_kind, 0) + 1
            
            # Calculate section content type distribution
            section_chunks = section.get('chunks', [])
            if section_chunks:
                prose_count = sum(1 for ch in section_chunks if ch.get('content_type') == 'prose')
                code_count = sum(1 for ch in section_chunks if ch.get('content_type') == 'code')
                semi_count = sum(1 for ch in section_chunks if ch.get('content_type') == 'semi')
                
                # Add section-level metadata
                section['content_distribution'] = {
                    'prose': prose_count,
                    'code': code_count,
                    'semi': semi_count,
                    'total': len(section_chunks)
                }
                
                # Calculate average code score for section
                code_scores = [ch.get('code_score', 0) for ch in section_chunks]
                section['avg_code_score'] = sum(code_scores) / len(code_scores) if code_scores else 0
        
        print(f"   Sections found: {len(sections)}")
        for stype, count in section_types.items():
            print(f"   - {stype.title()}: {count}")
        
        # Store section analysis for later use
        self._last_section_types = section_types
        
        # Apply enhanced cleaning
        try:
            sections_kept = TextCleaner.clean_to_sentences(
                sections,
                sentence_field="best_sentence",
                min_sentences=3,
                min_sentence_len=50,    # Slightly longer minimum
                dupe_jaccard=0.85,      # Stricter duplicate detection
                max_dupe_ratio=0.4,     # Lower redundancy tolerance
            )
        except Exception:
            sections_kept = sections
        
        # Generate summaries
        q_vec = None
        if query and self.vectorizer:
            q_vec = self.vectorizer.vectorize_sentences([query])[0]["embedding"].astype(np.float32)
        
        # Section summaries with better parameters
        section_summaries = Builder.section_summary_from_pages(
            sections=sections_kept, 
            vec=self.vectorizer, 
            q_vec=q_vec, 
            k_min=4,      # Slightly more sentences per section
            k_max=10,     # Higher maximum
            prune_sections=True
        )
        
        # Global summary with optimization
        global_summary_sents = Builder.global_summary_from_pages(
            chunks_with_best=chunks, 
            vec=self.vectorizer, 
            q_vec=q_vec, 
            target=90,    # Slightly more sentences
            as_text=False
        )
        
        summary_text = Builder.global_summary_from_pages(
            chunks_with_best=chunks, 
            vec=self.vectorizer, 
            q_vec=q_vec,
            target=90, 
            as_text=True, 
            wrap=100, 
            max_sent_per_para=4
        )
        
        return {
            'chunks': chunks,
            'sections_kept': sections_kept,
            'section_summaries': section_summaries,
            'global_summary_sents': global_summary_sents,
            'summary_text': summary_text,
            'sections_analysis': {
                'section_types': getattr(self, '_last_section_types', {}),
                'enhanced_structure': True,
                'structure_identifier_used': True
            }
        }
    
    def enhanced_evaluation(self, summary_text: str, section_summaries: List[List[str]], 
                          chunks: List[Dict], adaptive_analysis: Optional[Dict] = None) -> Dict[str, Any]:
        """Perform enhanced evaluation with adaptive config based on book type"""
        if not HAS_EVALUATION:
            return {'overall_score': 0.0, 'error': 'Evaluator not available'}
        
        # Create adaptive evaluator if we have book analysis
        if adaptive_analysis and not self.evaluator:
            eval_config = self.base_eval_config
            
            # Apply adaptive adjustments to evaluation config
            eval_adjustments = adaptive_analysis['adjustments']['evaluation_adjustments']
            book_type = adaptive_analysis['characteristics'].book_type
            
            print(f"🎯 Applying {book_type}-specific evaluation adjustments...")
            
            # Adjust weights based on book type
            if 'grammaticality_weight' in eval_adjustments:
                eval_config.grammaticality_weight = eval_adjustments['grammaticality_weight']
            if 'non_redundancy_weight' in eval_adjustments:
                eval_config.non_redundancy_weight = eval_adjustments['non_redundancy_weight']
            if 'coherency_weight' in eval_adjustments:
                eval_config.coherency_weight = eval_adjustments['coherency_weight']
            
            # Adjust thresholds for equation-heavy books
            if book_type in ['physics', 'mathematics']:
                if eval_config.non_redundancy_config:
                    eval_config.non_redundancy_config.similarity_threshold = 0.6  # More lenient
                if eval_config.coherency_config:
                    eval_config.coherency_config.coherence_threshold = 0.25  # More lenient
            
            # Create evaluator with adaptive config
            self.evaluator = ComprehensiveEvaluator(eval_config)
        
        elif not self.evaluator:
            # Fallback to base config
            self.evaluator = ComprehensiveEvaluator(self.base_eval_config)
        
        print("📊 Performing enhanced evaluation...")
        
        try:
            # Prepare source documents
            source_docs = [ch.get("text", "") for ch in chunks]
            
            # Prepare evaluation input with better content mixing
            flat_sections = []
            for sec_sents in section_summaries:
                for s in sec_sents[:3]:  # Limit sentences per section
                    if isinstance(s, str):
                        flat_sections.append(s)
                    elif hasattr(s, 'get'):
                        flat_sections.append(s.get("summary", str(s)))
            
            # Create evaluation input with balanced content
            eval_input = summary_text
            if flat_sections:
                section_text = " ".join(flat_sections[:150])  # Limit total sections
                eval_input += "\n\n" + section_text
            
            # Perform evaluation
            eval_result = self.evaluator.evaluate_summary(
                summary=eval_input, 
                source_documents=source_docs
            )
            
            return eval_result
            
        except Exception as e:
            print(f"⚠️  Evaluation failed: {e}")
            return {'overall_score': 0.0, 'error': str(e)}
    
    def process_book(
    self,
    pdf_path: str,
    query: Optional[str] = None,
    *,
    until: Literal["summary", "full"] = "full"
) -> Dict[str, Any]:
        """Complete enhanced book processing pipeline"""
        start_time = time.time()
        
        print(f"🚀 Enhanced Book Processing: {Path(pdf_path).name}")
        print(f"🔧 Enhanced tools: {'Enabled' if self.use_enhanced else 'Disabled'}")
        
        # Initialize performance tracking
        if self.use_enhanced and self.performance_optimizer:
            print(f"📊 Performance optimization: Enabled (caching + batch processing)")
            self.performance_optimizer.start_stage("total_processing")
        
        # Step 1: Extract and enhance pages
        if self.use_enhanced and self.performance_optimizer:
            self.performance_optimizer.start_stage("pdf_extraction")
        
        chunks = self.extract_and_enhance_pages(pdf_path)
        if not chunks:
            return {'error': 'No content extracted'}
        
        if self.use_enhanced and self.performance_optimizer:
            self.performance_optimizer.end_stage("pdf_extraction")
        
        # Step 1.5: Adaptive book analysis (NEW - Universal detection!)
        adaptive_analysis = None
        if self.use_enhanced:
            print("🔍 Analyzing book type and characteristics...")
            if self.performance_optimizer:
                self.performance_optimizer.start_stage("adaptive_analysis")
            
            book_characteristics, adaptive_config, adaptive_adjustments = analyze_book_automatically(chunks)
            adaptive_analysis = {
                'characteristics': book_characteristics,
                'adaptive_config': adaptive_config,
                'adjustments': adaptive_adjustments
            }
            
            print(f"📖 Detected book type: {book_characteristics.book_type} (confidence: {book_characteristics.confidence:.2f})")
            print(f"📊 Content analysis - Equations: {book_characteristics.equation_ratio:.2f}, Code: {book_characteristics.code_ratio:.2f}, Text: {book_characteristics.text_ratio:.2f}")
            print(f"⚙️  Processing strategy: {adaptive_adjustments['processing_recommendations']['recommended_approach']}")
            
            if self.performance_optimizer:
                self.performance_optimizer.end_stage("adaptive_analysis")
        
        # Step 2: Optional intelligent chunking
        if self.use_enhanced:
            if self.performance_optimizer:
                self.performance_optimizer.start_stage("intelligent_chunking")
            chunks = self.intelligent_chunking_workflow(chunks)
            if self.performance_optimizer:
                self.performance_optimizer.end_stage("intelligent_chunking")
        
        # Step 3: Extract keywords with caching
        full_text = "\n".join(ch.get("text", "") for ch in chunks)
        
        if self.use_enhanced and self.performance_optimizer:
            print("   Using cached keyword extraction...")
            # Create cached version of keyword extraction
            def extract_keywords_wrapper(text, top_k):
                return self.keyword_extractor.extract(text, top_k)
            
            cached_extract_keywords = self.performance_optimizer.create_cached_function(
                extract_keywords_wrapper
            )
            keywords_scored = cached_extract_keywords(full_text, 1000)
        else:
            keywords_scored = self.keyword_extractor.extract(full_text, top_k=1000)
        
        keywords = [kw for kw, _ in keywords_scored]
        print(f"✅ Extracted {len(keywords)} keywords")
        
        # Step 4: Enhanced summary generation
        summary_data = self.enhanced_summary_generation(chunks, keywords, query)
        
        if until == "summary":
            if self.use_enhanced and self.performance_optimizer:
                self.performance_optimizer.end_stage("total_processing")
               
            return {
                "processing_time": time.time() - start_time,
                "summary_text": summary_data["summary_text"],
                "section_summaries": summary_data["section_summaries"],
                # >>> TO JEST KLUCZOWE <<<
                "chunks": chunks,
                "keywords": keywords,
                "pages_processed": len(chunks),
                "global_summary_sents": summary_data.get("global_summary_sents", []),
                "document_structure": {
                    "sections_analysis": summary_data.get("sections_analysis", {})
                },
                "adaptive_analysis": adaptive_analysis,
            }
                
        evaluation = self.enhanced_evaluation(
            summary_data['summary_text'],
            summary_data['section_summaries'],
            chunks,
            adaptive_analysis  
        )
        
        # Compile results
        total_time = time.time() - start_time
        
        # Get performance statistics if available
        performance_stats = {}
        if self.use_enhanced and self.performance_optimizer:
            self.performance_optimizer.end_stage("total_processing")
            performance_stats = self.performance_optimizer.cleanup_and_stats()
        
        results = {
            'processing_time': total_time,
            'enhanced_mode': self.use_enhanced,
            'pages_processed': len(chunks),
            'sections': len(summary_data['sections_kept']),
            'global_sentences': len(summary_data['global_summary_sents']),
            'summary_text': summary_data['summary_text'],
            'section_summaries': summary_data['section_summaries'],
            'keywords': keywords,
            'evaluation': evaluation,
            'chunks': chunks,  
            'performance_stats': performance_stats,
            'adaptive_analysis': adaptive_analysis, 
            'document_structure': {
                'sections_analysis': summary_data.get('sections_analysis', {}),
                'content_type_stats': getattr(self, '_last_content_stats', {}),
                'structure_quality': {
                    'sections_found': len(summary_data['sections_kept']),
                    'avg_section_size': len(chunks) / max(1, len(summary_data['sections_kept'])),
                    'structure_detected': len(summary_data['sections_kept']) > 3
                }
            }
        }
        
        return results


def main(pdf_path: str, query: Optional[str] = None, use_enhanced: bool = True):
    """Main processing function"""
    processor = EnhancedBookProcessor(use_enhanced_tools=use_enhanced)
    
    # Process the book
    results = processor.process_book(pdf_path, query)
    
    if 'error' in results:
        print(f"❌ Processing failed: {results['error']}")
        return
    
    # Create output directory
    run_dir = Path("runs_enhanced") / Path(pdf_path).stem
    run_dir.mkdir(parents=True, exist_ok=True)
    
    # Save results
    print(f"\n💾 Saving results to: {run_dir}")
    
    # Save summary
    with open(run_dir / "summary.txt", "w", encoding="utf-8") as f:
        f.write(f"# Enhanced Summary: {Path(pdf_path).name}\n\n")
        f.write(f"**Method:** {'Enhanced' if use_enhanced else 'Standard'} processing\n")
        f.write(f"**Keywords:** {', '.join(results['keywords'][:12])}\n\n")
        f.write("## Global Summary\n\n")
        f.write(results['summary_text'] + "\n")
    
    # Save section summaries
    with open(run_dir / "section_summaries.md", "w", encoding="utf-8") as f:
        for si, sents in enumerate(results['section_summaries'], 1):
            f.write(f"### Section {si}\n")
            for s in sents:
                sentence = s if isinstance(s, str) else str(s)
                f.write(f"- {sentence}\n")
            f.write("\n")
    
    # Save evaluation
    with open(run_dir / "evaluation.json", "w", encoding="utf-8") as f:
        json.dump(results['evaluation'], f, indent=2)
    
    # Save keywords
    with open(run_dir / "keywords.json", "w", encoding="utf-8") as f:
        json.dump(results['keywords'], f, indent=2, ensure_ascii=False)
    
    # Save performance metrics
    performance = {
        'processing_time': results['processing_time'],
        'enhanced_mode': results['enhanced_mode'],
        'pages_processed': results['pages_processed'],
        'sections': results['sections'],
        'global_sentences': results['global_sentences'],
        'method': 'enhanced_pipeline' if use_enhanced else 'standard_pipeline'
    }
    
    with open(run_dir / "performance.json", "w", encoding="utf-8") as f:
        json.dump(performance, f, indent=2)
    
    # Final report
    print(f"\n📊 FINAL RESULTS:")
    print(f"⏱️  Processing time: {results['processing_time']:.2f}s")
    print(f"📄 Pages processed: {results['pages_processed']}")
    print(f"📑 Sections: {results['sections']}")
    print(f"📝 Global sentences: {results['global_sentences']}")
    
    if 'overall_score' in results['evaluation']:
        score = results['evaluation']['overall_score']
        print(f"🎯 Overall Score: {score:.3f}")
        
        if score > 0.75:
            print("🎉 EXCELLENT! Target score achieved!")
        elif score > 0.65:
            print("👍 GOOD! Significant improvement!")
        elif score > 0.55:
            print("📈 BETTER! Progress made!")
        else:
            print("🔧 More optimization needed")
        
        # Show specific improvements
        if 'intrinsic' in results['evaluation']:
            intrinsic = results['evaluation']['intrinsic']
            if 'grammaticality' in intrinsic:
                cap_score = intrinsic['grammaticality'].get('capitalization_score', 0)
                print(f"   📝 Capitalization: {cap_score:.3f} (target: >0.80)")
            
            if 'non_redundancy' in intrinsic:
                non_red = intrinsic['non_redundancy'].get('non_redundancy_score', 0)
                print(f"   🔄 Non-redundancy: {non_red:.3f} (target: >0.70)")
    
    # Report document structure analysis
    if 'document_structure' in results:
        struct = results['document_structure']
        print(f"\n📑 Document Structure Analysis:")
        
        if 'content_type_stats' in struct and struct['content_type_stats']:
            content_stats = struct['content_type_stats']
            total = sum(content_stats.values())
            print(f"   Content Distribution:")
            for ctype, count in content_stats.items():
                pct = (count/total*100) if total > 0 else 0
                print(f"   - {ctype.title()}: {count} pages ({pct:.1f}%)")
        
        if 'structure_quality' in struct:
            quality = struct['structure_quality']
            print(f"   Structure Quality:")
            print(f"   - Sections detected: {quality.get('sections_found', 0)}")
            print(f"   - Average section size: {quality.get('avg_section_size', 0):.1f} pages")
            print(f"   - Well-structured: {'Yes' if quality.get('structure_detected', False) else 'No'}")
        
        if 'sections_analysis' in struct and struct['sections_analysis'].get('section_types'):
            section_types = struct['sections_analysis']['section_types']
            print(f"   Section Types Found:")
            for stype, count in section_types.items():
                print(f"   - {stype.title()}: {count}")
    
    # Show adaptive analysis report
    if 'adaptive_analysis' in results and results['adaptive_analysis']:
        adaptive = results['adaptive_analysis']
        characteristics = adaptive['characteristics']
        recommendations = adaptive['adjustments']['processing_recommendations']
        
        print(f"\n🧬 Adaptive Analysis Report:")
        print(f"   Book Type: {characteristics.book_type} (confidence: {characteristics.confidence:.1%})")
        print(f"   Content Distribution:")
        print(f"   - Text: {characteristics.text_ratio:.1%}")
        print(f"   - Equations: {characteristics.equation_ratio:.1%}")
        print(f"   - Code: {characteristics.code_ratio:.1%}")
        print(f"   - Figures: {characteristics.figure_ratio:.1%}")
        print(f"   Processing Strategy: {recommendations['recommended_approach']}")
        
        if 'special_handling' in recommendations:
            print(f"   Special Handling: {', '.join(recommendations['special_handling'])}")
    
    # Show performance report if available
    if 'performance_stats' in results and results['performance_stats']:
        perf_stats = results['performance_stats']
        print(f"\n🚀 Performance Report:")
        
        if 'total_processing_time' in perf_stats:
            print(f"   Total time: {perf_stats['total_processing_time']:.2f}s")
        
        if 'stage_times' in perf_stats and perf_stats['stage_times']:
            print(f"   Stage breakdown:")
            for stage, time_taken in perf_stats['stage_times'].items():
                print(f"   - {stage.replace('_', ' ').title()}: {time_taken:.2f}s")
        
        if 'cache_stats' in perf_stats:
            cache_stats = perf_stats['cache_stats']
            hit_rate = cache_stats.get('hit_rate', 0)
            print(f"   Cache performance: {hit_rate:.1%} hit rate")
            print(f"   Cache hits: {cache_stats.get('hits', 0)}, misses: {cache_stats.get('misses', 0)}")
        
        if 'batch_stats' in perf_stats:
            batch_stats = perf_stats['batch_stats']
            if batch_stats.get('processed_items', 0) > 0:
                print(f"   Batch processing: {batch_stats['processed_items']} items processed")
    
    print(f"\n✅ Results saved to: {run_dir}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/enhanced_book_analysis.py <path/to/file.pdf> [optional:QUERY] [--standard]")
        print("  --standard: Use standard processing (disable enhancements)")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    query = None
    use_enhanced = True
    
    # Parse arguments
    for arg in sys.argv[2:]:
        if arg == "--standard":
            use_enhanced = False
        else:
            query = arg
    
    main(pdf_path, query, use_enhanced)