"""Docker Hub API client for managing repository tags."""

from typing import Any, Dict, List, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .logger import get_logger

logger = get_logger()


class DockerHubClient:
    """Client for interacting with Docker Hub API."""

    BASE_URL = "https://hub.docker.com/v2"

    def __init__(self, username: str, token: str, repo: str):
        """
        Initialize Docker Hub client.

        Args:
            username: Docker Hub username
            token: Docker Hub access token or password
            repo: Repository in format 'username/repository'
        """
        self.username = username
        self.token = token
        self.repo = repo
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """Create a requests session with retry logic."""
        session = requests.Session()
        session.auth = (self.username, self.token)

        # Configure retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "DELETE"],
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def get_all_tags(self) -> List[Dict[str, Any]]:
        """
        Fetch all tags for the repository with pagination support.

        Returns:
            List of tag objects with metadata

        Raises:
            requests.HTTPError: If API request fails
        """
        tags = []
        url = f"{self.BASE_URL}/repositories/{self.repo}/tags?page_size=100"

        logger.info(f"Fetching tags from repository: {self.repo}")

        while url:
            try:
                response = self.session.get(url)
                response.raise_for_status()
                data = response.json()

                batch = data.get("results", [])
                tags.extend(batch)
                logger.debug(f"Fetched {len(batch)} tags (total: {len(tags)})")

                # Get next page URL
                url = data.get("next")

            except requests.HTTPError as e:
                logger.error(f"Failed to fetch tags: {e}")
                if e.response.status_code == 401:
                    logger.error("Authentication failed. Check your credentials.")
                elif e.response.status_code == 404:
                    logger.error(f"Repository not found: {self.repo}")
                raise

        logger.info(f"Total tags found: {len(tags)}")
        return tags

    def find_latest_tag(self, tags: List[Dict[str, Any]]) -> Optional[str]:
        """
        Find the most recently pushed tag based on last_updated timestamp.

        Args:
            tags: List of tag objects

        Returns:
            Name of the most recent tag, or None if no tags exist
        """
        if not tags:
            return None

        sorted_tags = sorted(
            tags,
            key=lambda t: t.get("last_updated", ""),
            reverse=True
        )

        latest_tag = sorted_tags[0]["name"]
        logger.debug(f"Most recent tag: {latest_tag}")
        return latest_tag

    def delete_tag(self, tag_name: str, dry_run: bool = False) -> bool:
        """
        Delete a specific tag from the repository.

        Args:
            tag_name: Name of the tag to delete
            dry_run: If True, only simulate deletion without executing

        Returns:
            True if deletion was successful (or simulated), False otherwise
        """
        if dry_run:
            logger.info(f"[DRY RUN] Would delete tag: {tag_name}")
            return True

        url = f"{self.BASE_URL}/repositories/{self.repo}/tags/{tag_name}/"

        try:
            logger.info(f"Deleting tag: {tag_name}")
            response = self.session.delete(url)

            if response.status_code in (200, 202, 204):
                logger.debug(f"Successfully deleted: {tag_name}")
                return True
            else:
                logger.error(
                    f"Failed to delete {tag_name}: "
                    f"HTTP {response.status_code} - {response.text}"
                )
                return False

        except requests.RequestException as e:
            logger.error(f"Error deleting {tag_name}: {e}")
            return False

    def cleanup(
        self,
        keep_tag: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Clean up old tags, keeping only the specified tag.

        Args:
            keep_tag: Tag name to keep (if None, keeps most recent)
            dry_run: If True, only simulate cleanup without executing

        Returns:
            Dictionary with cleanup statistics
        """
        tags = self.get_all_tags()

        if not tags:
            logger.warning("No tags found in repository")
            return {
                "total_tags": 0,
                "kept_tag": None,
                "deleted_count": 0,
                "failed_count": 0,
            }

        # Determine which tag to keep
        if keep_tag:
            # Verify the specified tag exists
            tag_names = [t["name"] for t in tags]
            if keep_tag not in tag_names:
                logger.error(f"Specified tag '{keep_tag}' not found in repository")
                logger.info(f"Available tags: {', '.join(tag_names)}")
                raise ValueError(f"Tag '{keep_tag}' does not exist")
        else:
            keep_tag = self.find_latest_tag(tags)

        logger.info(f"Keeping tag: {keep_tag}")

        # Delete all other tags
        deleted_count = 0
        failed_count = 0

        for tag_obj in tags:
            tag_name = tag_obj["name"]
            if tag_name != keep_tag:
                if self.delete_tag(tag_name, dry_run=dry_run):
                    deleted_count += 1
                else:
                    failed_count += 1

        return {
            "total_tags": len(tags),
            "kept_tag": keep_tag,
            "deleted_count": deleted_count,
            "failed_count": failed_count,
        }
