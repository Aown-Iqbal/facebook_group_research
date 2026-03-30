"""
Pain point analysis and categorization
"""

import re
from typing import List, Dict, Any, Set
from collections import Counter

from utils.config import Config
from utils.logger import LogMixin


class PainPointAnalyzer(LogMixin):
    """Analyze and categorize pain points from Facebook group posts"""

    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self._load_keyword_categories()

    def _load_keyword_categories(self) -> None:
        """Load pain point keyword categories from config"""
        self.keyword_categories = {
            "marketing": set(self.config.get("keywords.pain_points.marketing", [])),
            "technical": set(self.config.get("keywords.pain_points.technical", [])),
            "business": set(self.config.get("keywords.pain_points.business", [])),
            "platform_specific": set(self.config.get("keywords.pain_points.platform_specific", []))
        }

    def analyze_posts(self, posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze posts to extract and categorize pain points

        Args:
            posts: List of post dictionaries

        Returns:
            Analysis results with categorized pain points
        """
        self.logger.debug(f"Analyzing {len(posts)} posts for pain points")

        analysis = {
            "total_posts": len(posts),
            "posts_with_pain_points": 0,
            "pain_point_categories": {},
            "common_phrases": [],
            "top_issues": [],
            "sentiment_score": 0.0
        }

        if not posts:
            return analysis

        all_pain_points = []
        categorized_points = {category: [] for category in self.keyword_categories.keys()}

        for post in posts:
            post_content = post.get("content", "").lower()
            post_pain_points = self._extract_pain_points_from_text(post_content)

            if post_pain_points:
                analysis["posts_with_pain_points"] += 1
                all_pain_points.extend(post_pain_points)

                # Categorize pain points
                for point in post_pain_points:
                    category = self._categorize_pain_point(point)
                    if category:
                        categorized_points[category].append(point)

        # Analyze results
        analysis["pain_point_categories"] = {
            category: {
                "count": len(points),
                "examples": list(set(points))[:3]  # Top 3 unique examples
            }
            for category, points in categorized_points.items()
            if points
        }

        # Find common phrases
        if all_pain_points:
            analysis["common_phrases"] = self._find_common_phrases(all_pain_points)
            analysis["top_issues"] = self._extract_top_issues(all_pain_points)
            analysis["sentiment_score"] = self._calculate_sentiment_score(all_pain_points)

        self.logger.debug(f"Found pain points in {analysis['posts_with_pain_points']} posts")
        return analysis

    def _extract_pain_points_from_text(self, text: str) -> List[str]:
        """
        Extract pain points from text using keyword matching

        Args:
            text: Text to analyze

        Returns:
            List of pain point phrases
        """
        pain_points = []
        text_lower = text.lower()

        # Combine all keywords
        all_keywords = set()
        for category_keywords in self.keyword_categories.values():
            all_keywords.update(category_keywords)

        # Find keywords in text
        for keyword in all_keywords:
            keyword_lower = keyword.lower()
            if keyword_lower in text_lower:
                # Extract context around keyword
                context = self._extract_context(text_lower, keyword_lower)
                if context and context not in pain_points:
                    pain_points.append(context)

        return pain_points

    def _extract_context(self, text: str, keyword: str, context_size: int = 100) -> str:
        """
        Extract context around a keyword

        Args:
            text: Full text
            keyword: Keyword to find
            context_size: Number of characters to extract around keyword

        Returns:
            Context string
        """
        try:
            start = text.find(keyword)
            if start == -1:
                return ""

            # Extract context
            context_start = max(0, start - context_size)
            context_end = min(len(text), start + len(keyword) + context_size)

            context = text[context_start:context_end].strip()

            # Clean up context
            context = re.sub(r'\s+', ' ', context)  # Normalize whitespace
            context = context[:200]  # Limit length

            return context
        except Exception:
            return ""

    def _categorize_pain_point(self, pain_point: str) -> str:
        """
        Categorize a pain point

        Args:
            pain_point: Pain point text

        Returns:
            Category name or empty string
        """
        pain_point_lower = pain_point.lower()

        for category, keywords in self.keyword_categories.items():
            for keyword in keywords:
                if keyword.lower() in pain_point_lower:
                    return category

        return ""

    def _find_common_phrases(self, pain_points: List[str]) -> List[str]:
        """
        Find common phrases in pain points

        Args:
            pain_points: List of pain point texts

        Returns:
            List of common phrases
        """
        if not pain_points:
            return []

        # Extract 2-4 word phrases
        all_phrases = []
        for point in pain_points:
            words = point.split()
            for i in range(len(words) - 1):
                # 2-word phrases
                phrase = ' '.join(words[i:i+2])
                if len(phrase) > 3:  # Filter out very short phrases
                    all_phrases.append(phrase)

                # 3-word phrases
                if i < len(words) - 2:
                    phrase = ' '.join(words[i:i+3])
                    if len(phrase) > 5:
                        all_phrases.append(phrase)

        # Count and sort phrases
        phrase_counter = Counter(all_phrases)
        common_phrases = [phrase for phrase, count in phrase_counter.most_common(10) if count > 1]

        return common_phrases[:5]  # Return top 5

    def _extract_top_issues(self, pain_points: List[str]) -> List[str]:
        """
        Extract top issues from pain points

        Args:
            pain_points: List of pain point texts

        Returns:
            List of top issues
        """
        if not pain_points:
            return []

        # Common issue patterns
        issue_patterns = [
            r"(can'?t|cannot)\s+\w+",
            r"(not\s+working|not\s+functioning)",
            r"(problem\s+with|issue\s+with)",
            r"(how\s+to|how\s+do\s+I)",
            r"(why\s+is|why\s+are)",
            r"(need\s+help\s+with|struggling\s+with)",
            r"(broken|not\s+loading|error)",
            r"(slow|lagging|taking\s+too\s+long)",
            r"(expensive|cost\s+too\s+much|high\s+price)",
            r"(customer\s+service|support)"
        ]

        issues = []
        for point in pain_points:
            for pattern in issue_patterns:
                matches = re.findall(pattern, point, re.IGNORECASE)
                for match in matches:
                    if isinstance(match, tuple):
                        match = ' '.join(match)
                    if match and match not in issues:
                        issues.append(match)

        return issues[:5]  # Return top 5

    def _calculate_sentiment_score(self, pain_points: List[str]) -> float:
        """
        Calculate sentiment score for pain points (0-1, higher = more negative)

        Args:
            pain_points: List of pain point texts

        Returns:
            Sentiment score
        """
        if not pain_points:
            return 0.0

        # Negative sentiment indicators
        negative_words = {
            "can't", "cannot", "won't", "doesn't", "isn't", "aren't", "wasn't", "weren't",
            "problem", "issue", "error", "bug", "broken", "failed", "failure", "crash",
            "slow", "lag", "delay", "expensive", "costly", "high", "difficult", "hard",
            "complicated", "confusing", "frustrating", "annoying", "terrible", "awful",
            "bad", "poor", "weak", "limited", "restricted", "blocked", "banned",
            "suspended", "rejected", "denied", "lost", "missing", "gone", "disappeared"
        }

        # Positive sentiment indicators (less common in pain points)
        positive_words = {
            "fixed", "solved", "resolved", "worked", "helpful", "good", "great",
            "easy", "simple", "quick", "fast", "cheap", "affordable", "free"
        }

        total_words = 0
        negative_count = 0
        positive_count = 0

        for point in pain_points:
            words = point.lower().split()
            total_words += len(words)

            for word in words:
                if word in negative_words:
                    negative_count += 1
                elif word in positive_words:
                    positive_count += 1

        if total_words == 0:
            return 0.5  # Neutral

        # Calculate sentiment (more negative = higher score)
        negative_ratio = negative_count / total_words
        positive_ratio = positive_count / total_words

        # Score from 0 (very positive) to 1 (very negative)
        score = negative_ratio - (positive_ratio * 0.5)
        return max(0.0, min(1.0, score))

    def generate_summary(self, analysis: Dict[str, Any]) -> str:
        """
        Generate a human-readable summary of pain point analysis

        Args:
            analysis: Analysis results

        Returns:
            Summary text
        """
        if analysis["total_posts"] == 0:
            return "No posts to analyze."

        summary_parts = []

        # Basic stats
        pain_point_ratio = analysis["posts_with_pain_points"] / analysis["total_posts"]
        summary_parts.append(
            f"Found pain points in {analysis['posts_with_pain_points']} out of "
            f"{analysis['total_posts']} posts ({pain_point_ratio:.0%})."
        )

        # Category breakdown
        if analysis["pain_point_categories"]:
            summary_parts.append("\n**Top Categories:**")
            for category, data in analysis["pain_point_categories"].items():
                summary_parts.append(
                    f"- {category.title()}: {data['count']} mentions"
                )

        # Common phrases
        if analysis["common_phrases"]:
            summary_parts.append("\n**Common Phrases:**")
            for phrase in analysis["common_phrases"][:3]:
                summary_parts.append(f"- \"{phrase}\"")

        # Top issues
        if analysis["top_issues"]:
            summary_parts.append("\n**Top Issues:**")
            for issue in analysis["top_issues"][:3]:
                summary_parts.append(f"- {issue}")

        # Sentiment
        sentiment = analysis["sentiment_score"]
        if sentiment > 0.7:
            sentiment_text = "Very negative"
        elif sentiment > 0.4:
            sentiment_text = "Moderately negative"
        elif sentiment > 0.2:
            sentiment_text = "Slightly negative"
        else:
            sentiment_text = "Mostly neutral"

        summary_parts.append(f"\n**Overall Sentiment:** {sentiment_text}")

        return "\n".join(summary_parts)