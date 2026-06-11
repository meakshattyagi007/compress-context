import re
import math
import numpy as np
from app.services.tokenizer import tokenizer_service
from app.core.config import settings

# Common English stop words to make the application self-contained
STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", "arent", "as", "at",
    "be", "because", "been", "before", "being", "below", "between", "both", "but", "by", "cant", "cannot", "could",
    "couldnt", "did", "didnt", "do", "does", "doesnt", "doing", "dont", "down", "during", "each", "few", "for",
    "from", "further", "had", "hadnt", "has", "hasnt", "have", "havent", "having", "he", "hed", "hell", "hes",
    "her", "here", "heres", "hers", "herself", "him", "himself", "his", "how", "hows", "i", "id", "ill", "im",
    "ive", "if", "in", "into", "is", "isnt", "it", "its", "itself", "lets", "me", "more", "most", "mustnt", "my",
    "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our", "ours",
    "ourselves", "out", "over", "own", "same", "shant", "she", "shed", "shell", "shes", "should", "shouldnt",
    "so", "some", "such", "than", "that", "thats", "the", "their", "theirs", "them", "themselves", "then",
    "there", "theres", "these", "they", "theyd", "theyll", "theyre", "theyve", "this", "those", "through",
    "to", "too", "under", "until", "up", "very", "was", "wasnt", "we", "wed", "well", "were", "weve", "werent",
    "what", "whats", "when", "whens", "where", "wheres", "which", "while", "who", "whos", "whom", "why", "whys",
    "with", "wont", "would", "wouldnt", "you", "youd", "youll", "youre", "youve", "your", "yours", "yourself",
    "yourselves"
}

# Regex pattern mapping for replacing filler phrases case-insensitively.
# Words are wrapped in \b to match exact word boundaries.
FILLER_PHRASE_MAPPINGS = {
    r"\bin order to\b": "to",
    r"\bas a matter of fact\b": "actually",
    r"\bneedless to say\b": "",
    r"\bit is important to note that\b": "",
    r"\bfor all intents and purposes\b": "essentially",
    r"\bat the end of the day\b": "ultimately",
    r"\bfirst and foremost\b": "first",
    r"\bto be completely honest\b": "",
    r"\bwith that being said\b": "however",
    r"\bdue to the fact that\b": "because",
    r"\bin the event that\b": "if",
    r"\bat this point in time\b": "now",
    r"\bbasically\b": "",
    r"\bactually\b": "",
    r"\bessentially\b": "",
    r"\bsimply put\b": "",
}

class CompressorService:
    def clean_filler_phrases(self, text: str) -> str:
        """Applies regex replacements for filler phrases and normalizes spacing."""
        cleaned = text
        for pattern, replacement in FILLER_PHRASE_MAPPINGS.items():
            cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
        
        # Collapse multiple spaces or tabs
        cleaned = re.sub(r'[ \t]+', ' ', cleaned)
        # Normalize carriage returns and newlines
        cleaned = re.sub(r'\r\n', '\n', cleaned)
        # Collapse 3 or more consecutive newlines to maximum 2 newlines (preserves paragraph splits)
        cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
        
        # Clean up any residual spaces before punctuation
        cleaned = re.sub(r'\s+([.,!?;:])', r'\1', cleaned)
        
        return cleaned.strip()

    def split_into_sentences(self, text: str) -> list[str]:
        """Segments text into sentences while respecting common abbreviations."""
        if not text:
            return []
        
        # Split on sentence terminals followed by space or newline
        # Ignores abbreviations like 'e.g.', 'i.e.', 'vs.', 'Mr.', 'Dr.', etc.
        sentence_end = re.compile(
            r'(?<!\b[A-Za-z]\.)(?<!\b[A-Z][a-z]\.)(?<!e\.g\.)(?<!i\.e\.)(?<!vs\.)(?<=\.|\?|!)(?:\s|\n)+'
        )
        sentences = sentence_end.split(text)
        return [s.strip() for s in sentences if s.strip()]

    def _clean_word(self, word: str) -> str:
        """Strips punctuation and downcases a word for similarity matching."""
        return re.sub(r'[^\w\s]', '', word).lower()

    def compute_tfidf_vectors(self, sentences: list[str]) -> tuple[np.ndarray, list[str]]:
        """Computes TF-IDF vectors for sentences using pure numpy for zero-dependency execution."""
        tokenized_sentences = []
        for s in sentences:
            words = [self._clean_word(w) for w in s.split()]
            filtered = [w for w in words if w and w not in STOP_WORDS]
            tokenized_sentences.append(filtered)
        
        # Build vocabulary from all words
        vocabulary = sorted(list(set(w for s in tokenized_sentences for w in s)))
        if not vocabulary:
            vocabulary = ["__dummy__"]
            tokenized_sentences = [["__dummy__"] if not s else s for s in tokenized_sentences]
            
        word_to_idx = {word: i for i, word in enumerate(vocabulary)}
        num_sentences = len(sentences)
        num_words = len(vocabulary)
        
        # Compute Term Frequency (TF)
        tf = np.zeros((num_sentences, num_words))
        for i, s_words in enumerate(tokenized_sentences):
            for w in s_words:
                if w in word_to_idx:
                    tf[i, word_to_idx[w]] += 1
                    
        # Compute Document Frequency (DF)
        df = np.sum(tf > 0, axis=0)
        
        # Inverse Document Frequency (IDF) with smooth formulations
        idf = np.log((1 + num_sentences) / (1 + df)) + 1.0
        
        # TF-IDF calculation
        tfidf = tf * idf
        
        # L2 normalize each sentence's vector
        norms = np.linalg.norm(tfidf, axis=1, keepdims=True)
        # Avoid division by zero
        norms[norms == 0.0] = 1.0
        tfidf_normalized = tfidf / norms
        
        return tfidf_normalized, vocabulary

    def compress(self, text: str, target_ratio: float) -> dict:
        """
        Compresses input text to target_ratio by removing filler phrases, 
        eliminating semantic redundancy, and pruning less relevant sentences.
        
        Returns:
            dict containing counts, savings, and the compressed text.
        """
        # 1. Calculate original token count
        original_tokens = tokenizer_service.count_tokens(text)
        
        # If text is very short or ratio is 1.0, return as-is
        if original_tokens <= 5 or target_ratio >= 1.0:
            return {
                "original_token_count": original_tokens,
                "compressed_token_count": original_tokens,
                "tokens_saved": 0,
                "cost_saved_estimation": 0.0,
                "compressed_text": text
            }
            
        target_tokens = math.ceil(original_tokens * target_ratio)
        
        # 2. Apply deterministic text and filler cleaning
        cleaned_text = self.clean_filler_phrases(text)
        
        # 3. Segment sentences
        sentences = self.split_into_sentences(cleaned_text)
        if len(sentences) <= 1:
            # Cannot compress further at sentence level
            compressed_tokens = tokenizer_service.count_tokens(cleaned_text)
            tokens_saved = max(0, original_tokens - compressed_tokens)
            cost_saved = tokens_saved * settings.DEFAULT_INPUT_TOKEN_COST
            return {
                "original_token_count": original_tokens,
                "compressed_token_count": compressed_tokens,
                "tokens_saved": tokens_saved,
                "cost_saved_estimation": cost_saved,
                "compressed_text": cleaned_text
            }
            
        # 4. Generate semantic sentence vectors (TF-IDF)
        tfidf, _ = self.compute_tfidf_vectors(sentences)
        
        # Cosine similarity matrix between all sentences
        # Since rows are L2 normalized, dot product is cosine similarity
        similarity_matrix = np.dot(tfidf, tfidf.T)
        
        # 5. Redundancy Elimination (Semantic Distance Pruning)
        # If sentence J is highly similar (>0.75) to an earlier sentence I, we mark J for pruning
        pruned_indices = set()
        redundancy_threshold = 0.75
        
        for i in range(len(sentences)):
            if i in pruned_indices:
                continue
            for j in range(i + 1, len(sentences)):
                if j in pruned_indices:
                    continue
                if similarity_matrix[i, j] > redundancy_threshold:
                    pruned_indices.add(j)
                    
        # Apply redundancy filter
        remaining_indices = [idx for idx in range(len(sentences)) if idx not in pruned_indices]
        
        # Reconstruct text after redundancy pruning
        reconstructed = " ".join([sentences[idx] for idx in remaining_indices])
        current_tokens = tokenizer_service.count_tokens(reconstructed)
        
        # Keep at least a small subset of sentences to maintain meaning (e.g. 15% or at least 2 sentences)
        min_keep = max(1, min(len(sentences), 2))
        
        # 6. Centroid Relevance Pruning
        # If we are still above the target token count, prune sentences furthest from document centroid
        if current_tokens > target_tokens and len(remaining_indices) > min_keep:
            # Document centroid is the mean TF-IDF vector of all sentences
            centroid = np.mean(tfidf, axis=0)
            centroid_norm = np.linalg.norm(centroid)
            if centroid_norm > 0.0:
                centroid = centroid / centroid_norm
                
            # Compute similarity of each sentence to the centroid
            centroid_similarities = np.dot(tfidf, centroid)
            
            # Pair remaining indices with their centroid similarities
            remaining_similarities = [(idx, centroid_similarities[idx]) for idx in remaining_indices]
            
            # Sort remaining sentences by centroid similarity (lowest similarity first)
            # We prune the least similar sentences first
            remaining_similarities.sort(key=lambda x: x[1])
            
            # Iteratively prune sentences
            for idx, sim in remaining_similarities:
                if len(remaining_indices) <= min_keep:
                    break
                
                remaining_indices.remove(idx)
                # Recalculate tokens
                reconstructed = " ".join([sentences[k] for k in sorted(remaining_indices)])
                current_tokens = tokenizer_service.count_tokens(reconstructed)
                
                if current_tokens <= target_tokens:
                    break
                    
        # 7. Final Reconstruction
        # Sort remaining indices to maintain original relative ordering of context
        final_indices = sorted(remaining_indices)
        compressed_text = " ".join([sentences[idx] for idx in final_indices])
        
        # Safety check if empty
        if not compressed_text.strip():
            compressed_text = cleaned_text
            
        final_tokens = tokenizer_service.count_tokens(compressed_text)
        tokens_saved = max(0, original_tokens - final_tokens)
        cost_saved = tokens_saved * settings.DEFAULT_INPUT_TOKEN_COST
        
        return {
            "original_token_count": original_tokens,
            "compressed_token_count": final_tokens,
            "tokens_saved": tokens_saved,
            "cost_saved_estimation": round(cost_saved, 6),
            "compressed_text": compressed_text
        }

# Singleton instance
compressor_service = CompressorService()
