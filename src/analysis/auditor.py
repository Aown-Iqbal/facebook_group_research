"""
Facebook group quality auditor
"""

import re
from typing import List, Dict, Any, Tuple
from datetime import datetime, timedelta

from utils.config import Config
from utils.logger import LogMixin


class GroupAuditor(LogMixin):
    """Audit Facebook groups for quality and relevance"""

    def __init__(self, config: Config):
        super().__init__()
        self.config = config

    def audit_group(self, group_info: Dict[str, Any], posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Audit a group based on posts and group information

        Args:
            group_info: Group metadata
            posts: List of recent posts

        Returns:
            Audit result dictionary
        """
        self.logger.debug(f"Auditing group: {group_info.get('name', 'Unknown')}")

        audit_result = {
            "passed": False,
            "quality_score": 0.0,
            "failure_reason": "",
            "metrics": {}
        }

        try:
            # Check if we have enough posts to audit
            if len(posts) < self.config.get("audit.posts_to_check", 10) // 2:
                audit_result["failure_reason"] = "Insufficient posts for audit"
                return audit_result

            # Calculate metrics
            metrics = self._calculate_metrics(posts)

            # Check engagement requirements
            engagement_passed = self._check_engagement(metrics)
            if not engagement_passed["passed"]:
                audit_result["failure_reason"] = engagement_passed["reason"]
                return audit_result

            # Check spam threshold
            spam_passed = self._check_spam_threshold(metrics)
            if not spam_passed["passed"]:
                audit_result["failure_reason"] = spam_passed["reason"]
                return audit_result

            # Calculate quality score
            quality_score = self._calculate_quality_score(metrics, group_info)

            # Update audit result
            audit_result.update({
                "passed": True,
                "quality_score": quality_score,
                "metrics": metrics,
                "engagement_check": engagement_passed,
                "spam_check": spam_passed
            })

            self.logger.debug(f"Group passed audit with score: {quality_score:.1f}")
            return audit_result

        except Exception as e:
            self.logger.error(f"Error auditing group: {str(e)}")
            audit_result["failure_reason"] = f"Audit error: {str(e)}"
            return audit_result

    def _calculate_metrics(self, posts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate various metrics from posts

        Args:
            posts: List of post dictionaries

        Returns:
            Dictionary of calculated metrics
        """
        metrics = {
            "total_posts": len(posts),
            "posts_with_comments": 0,
            "posts_with_5plus_comments": 0,
            "total_comments": 0,
            "total_reactions": 0,
            "total_shares": 0,
            "spam_posts": 0,
            "pain_point_posts": 0,
            "unique_commenters_estimate": 0,
            "avg_comments_per_post": 0.0,
            "avg_reactions_per_post": 0.0,
            "spam_ratio": 0.0,
            "pain_point_ratio": 0.0
        }

        if not posts:
            return metrics

        # Track comment authors (estimated)
        comment_authors = set()

        for post in posts:
            # Count posts with comments
            comment_count = post.get("comment_count", 0)
            if comment_count > 0:
                metrics["posts_with_comments"] += 1
                metrics["total_comments"] += comment_count

                # Count posts with 5+ comments
                if comment_count >= self.config.get("audit.min_comments_per_post", 5):
                    metrics["posts_with_5plus_comments"] += 1

                # Estimate unique commenters (assume 2 comments per user on average)
                estimated_authors = min(comment_count // 2, 10)
                comment_authors.update([f"author_{i}" for i in range(estimated_authors)])

            # Count reactions and shares
            metrics["total_reactions"] += post.get("reaction_count", 0)
            metrics["total_shares"] += post.get("share_count", 0)

            # Check for spam
            if self._is_spam_post(post):
                metrics["spam_posts"] += 1

            # Check for pain points
            if self._contains_pain_points(post):
                metrics["pain_point_posts"] += 1

        # Calculate averages
        metrics["avg_comments_per_post"] = metrics["total_comments"] / len(posts)
        metrics["avg_reactions_per_post"] = metrics["total_reactions"] / len(posts)

        # Calculate ratios
        metrics["spam_ratio"] = metrics["spam_posts"] / len(posts)
        metrics["pain_point_ratio"] = metrics["pain_point_posts"] / len(posts)

        # Estimate unique commenters
        metrics["unique_commenters_estimate"] = len(comment_authors)

        return metrics

    def _check_engagement(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check if group meets engagement requirements

        Args:
            metrics: Calculated metrics

        Returns:
            Engagement check result
        """
        result = {
            "passed": False,
            "reason": "",
            "details": {}
        }

        min_posts_with_comments = self.config.get("audit.posts_to_check", 10) // 2
        min_unique_commenters = self.config.get("audit.min_unique_commenters", 3)

        # Check posts with 5+ comments
        if metrics["posts_with_5plus_comments"] < min_posts_with_comments:
            result["reason"] = f"Insufficient engaged posts ({metrics['posts_with_5plus_comments']}/{min_posts_with_comments})"
            result["details"] = {
                "posts_with_5plus_comments": metrics["posts_with_5plus_comments"],
                "required": min_posts_with_comments
            }
            return result

        # Check unique commenters
        if metrics["unique_commenters_estimate"] < min_unique_commenters:
            result["reason"] = f"Insufficient unique commenters ({metrics['unique_commenters_estimate']}/{min_unique_commenters})"
            result["details"] = {
                "unique_commenters": metrics["unique_commenters_estimate"],
                "required": min_unique_commenters
            }
            return result

        result["passed"] = True
        result["details"] = {
            "posts_with_5plus_comments": metrics["posts_with_5plus_comments"],
            "unique_commenters": metrics["unique_commenters_estimate"]
        }

        return result

    def _check_spam_threshold(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check if group exceeds spam threshold

        Args:
            metrics: Calculated metrics

        Returns:
            Spam check result
        """
        result = {
            "passed": False,
            "reason": "",
            "details": {}
        }

        spam_threshold = self.config.get("audit.spam_threshold", 0.5)

        if metrics["spam_ratio"] >= spam_threshold:
            result["reason"] = f"Spam ratio too high ({metrics['spam_ratio']:.1%} >= {spam_threshold:.1%})"
            result["details"] = {
                "spam_ratio": metrics["spam_ratio"],
                "threshold": spam_threshold,
                "spam_posts": metrics["spam_posts"],
                "total_posts": metrics["total_posts"]
            }
            return result

        result["passed"] = True
        result["details"] = {
            "spam_ratio": metrics["spam_ratio"],
            "spam_posts": metrics["spam_posts"]
        }

        return result

    def _calculate_quality_score(self, metrics: Dict[str, Any], group_info: Dict[str, Any]) -> float:
        """
        Calculate overall quality score (0-10)

        Args:
            metrics: Calculated metrics
            group_info: Group metadata

        Returns:
            Quality score from 0 to 10
        """
        score = 5.0  # Base score

        # Engagement score (max +3)
        engagement_score = min(metrics["avg_comments_per_post"] / 5, 3.0)
        score += engagement_score

        # Activity score (max +2)
        activity_score = min(metrics["total_posts"] / 20, 2.0)
        score += activity_score

        # Pain point ratio score (max +2)
        pain_point_score = metrics["pain_point_ratio"] * 2
        score += pain_point_score

        # Spam penalty (max -2)
        spam_penalty = metrics["spam_ratio"] * 2
        score -= spam_penalty

        # Member count bonus (max +1)
        member_count = group_info.get("member_count", 0)
        if member_count > 10000:
            score += 1.0
        elif member_count > 50000:
            score += 1.5

        # Ensure score is within bounds
        return max(0.0, min(10.0, score))

    def _is_spam_post(self, post: Dict[str, Any]) -> bool:
        """
        Check if a post is spam

        Args:
            post: Post dictionary

        Returns:
            True if post is spam
        """
        content = post.get("content", "").lower()
        spam_keywords = self.config.get("audit.spam_keywords", [])

        # Check for spam keywords
        for keyword in spam_keywords:
            if keyword.lower() in content:
                return True

        # Check for promotional patterns
        promotional_patterns = [
            r"buy\s+now",
            r"limited\s+time",
            r"discount\s+code",
            r"click\s+here",
            r"link\s+in\s+bio",
            r"dm\s+for\s+details",
            r"message\s+me"
        ]

        for pattern in promotional_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return True

        # Check for excessive emojis or special characters
        emoji_count = len(re.findall(r'[^\w\s.,!?]', content))
        if emoji_count > 10 and len(content) < 100:
            return True

        return False

    def _contains_pain_points(self, post: Dict[str, Any]) -> bool:
        """
        Check if post contains pain point keywords

        Args:
            post: Post dictionary

        Returns:
            True if post contains pain points
        """
        content = post.get("content", "").lower()
        pain_point_keywords = self.config.get("audit.pain_point_keywords", [])

        for keyword in pain_point_keywords:
            if keyword.lower() in content:
                return True

        return False

    def extract_pain_points(self, posts: List[Dict[str, Any]]) -> List[str]:
        """
        Extract common pain points from posts

        Args:
            posts: List of post dictionaries

        Returns:
            List of pain point summaries
        """
        pain_points = []
        pain_point_keywords = self.config.get("audit.pain_point_keywords", [])

        for post in posts:
            content = post.get("content", "").lower()

            for keyword in pain_point_keywords:
                keyword_lower = keyword.lower()
                if keyword_lower in content:
                    # Extract context around keyword
                    start = max(0, content.find(keyword_lower) - 50)
                    end = min(len(content), content.find(keyword_lower) + len(keyword_lower) + 50)

                    context = content[start:end].strip()
                    if context and context not in pain_points:
                        pain_points.append(context)

        # Limit to top pain points
        return pain_points[:5]

    def calculate_activity_level(self, posts: List[Dict[str, Any]]) -> str:
        """
        Calculate activity level based on post frequency

        Args:
            posts: List of post dictionaries

        Returns:
            Activity level string
        """
        if not posts:
            return "inactive"

        # Estimate posts per day (assuming posts from last week)
        recent_posts = [p for p in posts if self._is_recent_post(p)]
        posts_per_day = len(recent_posts) / 7

        activity_levels = self.config.get("reporting.activity_levels", {})

        if posts_per_day >= 20:
            return activity_levels.get("high", "High - 20+ posts/day")
        elif posts_per_day >= 10:
            return activity_levels.get("medium", "Medium - 10-19 posts/day")
        elif posts_per_day >= 1:
            return activity_levels.get("low", "Low - 1-9 posts/day")
        else:
            return activity_levels.get("inactive", "Inactive - <1 post/day")

    def _is_recent_post(self, post: Dict[str, Any]) -> bool:
        """
        Check if post is recent (within last week)

        Args:
            post: Post dictionary

        Returns:
            True if post is recent
        """
        timestamp = post.get("timestamp", "")

        # Parse timestamp (simplified)
        if "hr" in timestamp or "min" in timestamp:
            return True
        elif "day" in timestamp:
            try:
                days = int(re.search(r'\d+', timestamp).group())
                return days <= 7
            except:
                return False

        return False  # Unknown timestamp, assume not recent