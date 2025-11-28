"""Command-line interface for Docker Hub cleanup tool."""

import argparse
import sys
from typing import Optional

from .client import DockerHubClient
from .config import load_settings
from .logger import setup_logger, get_logger


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Clean up old Docker images from Docker Hub repositories",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry run to preview deletions
  dockerhub-cleanup --dry-run

  # Keep a specific tag instead of auto-detecting
  dockerhub-cleanup --keep-tag v1.0.0

  # Skip confirmation prompt
  dockerhub-cleanup --yes

  # Enable verbose logging
  dockerhub-cleanup --verbose

Environment Variables:
  DOCKERHUB_USERNAME    Docker Hub username (required)
  DOCKERHUB_TOKEN       Docker Hub access token (required)
  DOCKERHUB_REPO        Repository name in format 'username/repo' (required)
  LOG_LEVEL             Logging level (default: INFO)
        """,
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview deletions without actually deleting tags",
    )

    parser.add_argument(
        "--keep-tag",
        type=str,
        metavar="TAG",
        help="Specific tag to keep (default: most recently pushed tag)",
    )

    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip confirmation prompt and proceed with deletion",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose (DEBUG) logging",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0",
    )

    return parser.parse_args()


def confirm_deletion(stats_preview: dict) -> bool:
    """
    Prompt user for confirmation before deletion.

    Args:
        stats_preview: Dictionary with deletion preview stats

    Returns:
        True if user confirms, False otherwise
    """
    print("\n" + "=" * 60)
    print("DELETION PREVIEW")
    print("=" * 60)
    print(f"Total tags found:     {stats_preview['total_tags']}")
    print(f"Tag to keep:          {stats_preview['kept_tag']}")
    print(f"Tags to be deleted:   {stats_preview['delete_count']}")
    print("=" * 60)

    if stats_preview['delete_count'] == 0:
        print("\nNo tags to delete.")
        return False

    print("\n⚠️  WARNING: This action cannot be undone!")
    response = input("\nProceed with deletion? [y/N]: ").strip().lower()
    return response in ("y", "yes")


def main() -> int:
    """
    Main entry point for the CLI.

    Returns:
        Exit code (0 for success, 1 for error)
    """
    args = parse_args()

    # Load configuration
    try:
        settings = load_settings()
    except SystemExit:
        return 1

    # Setup logging
    log_level = "DEBUG" if args.verbose else settings.log_level
    logger = setup_logger(level=log_level)

    logger.info("Docker Hub Cleanup Tool v1.0.0")
    logger.info(f"Repository: {settings.dockerhub_repo}")

    if args.dry_run:
        logger.info("Running in DRY RUN mode - no tags will be deleted")

    # Initialize Docker Hub client
    try:
        client = DockerHubClient(
            username=settings.dockerhub_username,
            token=settings.dockerhub_token,
            repo=settings.dockerhub_repo,
        )
    except Exception as e:
        logger.error(f"Failed to initialize Docker Hub client: {e}")
        return 1

    # Fetch tags and prepare deletion plan
    try:
        tags = client.get_all_tags()

        if not tags:
            logger.warning("No tags found in repository. Nothing to clean up.")
            return 0

        # Determine which tag to keep
        keep_tag = args.keep_tag or client.find_latest_tag(tags)

        if not keep_tag:
            logger.error("Could not determine which tag to keep")
            return 1

        # Calculate deletion stats
        delete_count = sum(1 for t in tags if t["name"] != keep_tag)

        stats_preview = {
            "total_tags": len(tags),
            "kept_tag": keep_tag,
            "delete_count": delete_count,
        }

        # Confirm deletion (unless --yes or --dry-run)
        if not args.dry_run and not args.yes:
            if not confirm_deletion(stats_preview):
                logger.info("Cleanup cancelled by user")
                return 0

        # Execute cleanup
        logger.info("\nStarting cleanup...")
        results = client.cleanup(keep_tag=keep_tag, dry_run=args.dry_run)

        # Display results
        print("\n" + "=" * 60)
        print("CLEANUP SUMMARY")
        print("=" * 60)
        print(f"Total tags:           {results['total_tags']}")
        print(f"Tag kept:             {results['kept_tag']}")
        print(f"Tags deleted:         {results['deleted_count']}")
        if results['failed_count'] > 0:
            print(f"Failed deletions:     {results['failed_count']}")
        print("=" * 60)

        if args.dry_run:
            logger.info("\nDry run complete. No tags were actually deleted.")
        else:
            logger.info("\nCleanup complete!")
            
            # Inform about untagged images if tags were deleted
            if results['deleted_count'] > 0:
                print("\nℹ️  Note: Untagged images (dangling manifests) cannot be deleted via")
                print("   Docker Hub's API. Docker Hub's internal garbage collection will")
                print("   eventually clean them up, but this may take some time.")
                print("   See README for more details on this limitation.")

        return 0 if results['failed_count'] == 0 else 1

    except ValueError as e:
        logger.error(str(e))
        return 1
    except Exception as e:
        logger.error(f"Unexpected error during cleanup: {e}", exc_info=args.verbose)
        return 1


if __name__ == "__main__":
    sys.exit(main())
