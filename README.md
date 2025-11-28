# Docker Hub Cleanup Tool

> **Automatically clean up old Docker images from your Docker Hub repository to save storage and reduce costs.**

Instead of manually deleting tags one by one, this tool connects to Docker Hub, identifies the most recently pushed image, and removes everything else—keeping your repository lean, organized, and cost-effective.

## Features

- **Secure**: Uses environment variables for credentials (never hardcoded)
- **Smart**: Automatically keeps the most recently pushed tag
- **Safe**: Dry-run mode and confirmation prompts prevent accidents
- **Informative**: Detailed logging with color-coded output
- **Configurable**: CLI options for custom behavior
- **Professional**: Built with industry best practices (pydantic, type hints, error handling)

> **Note**: This tool works with **tagged images only**. Docker Hub's API does not expose untagged manifests. See [Known Limitations](#known-limitations) for details.

## Requirements

- Python 3.8 or higher
- Docker Hub account with access token
- Repository with tags to clean up

## Installation

### Option 1: Install from source (recommended for development)

```bash
git clone https://github.com/eddiegulay/docker-clean.git
cd docker-clean
pip install -e .
```

### Option 2: Install dependencies only

```bash
pip install -r requirements.txt
```

## Configuration

### 1. Create a Docker Hub Access Token

1. Log in to [Docker Hub](https://hub.docker.com/)
2. Go to **Account Settings** → **Security** → **New Access Token**
3. Create a token with **Read & Delete** permissions
4. Copy the token (you won't see it again!)

### 2. Set up environment variables

**Option A: Using `.env` file (recommended)**

```bash
cp .env.example .env
# Edit .env with your credentials
```

```bash
# .env
DOCKERHUB_USERNAME=your-username
DOCKERHUB_TOKEN=dckr_pat_xxxxxxxxxxxxx
DOCKERHUB_REPO=username/repository
```

**Option B: Export environment variables**

```bash
export DOCKERHUB_USERNAME="your-username"
export DOCKERHUB_TOKEN="dckr_pat_xxxxxxxxxxxxx"
export DOCKERHUB_REPO="username/repository"
```

## Usage

### Basic usage

```bash
dockerhub-cleanup
```

This will:
1. Fetch all tags from your repository
2. Identify the most recently pushed tag
3. Ask for confirmation
4. Delete all other tags

### Dry run (preview without deleting)

```bash
dockerhub-cleanup --dry-run
```

**Always run a dry run first** to see what will be deleted!

### Keep a specific tag

```bash
dockerhub-cleanup --keep-tag latest
```

### Skip confirmation prompt

```bash
dockerhub-cleanup --yes
```

⚠️ **Use with caution!** This will delete tags without asking.

### Enable verbose logging

```bash
dockerhub-cleanup --verbose
```

### Combine options

```bash
dockerhub-cleanup --keep-tag v1.0.0 --dry-run --verbose
```

## Security Best Practices

1. **Never commit `.env` files** - They're already in `.gitignore`
2. **Use access tokens, not passwords** - More secure and can be revoked
3. **Limit token permissions** - Only grant Read & Delete access
4. **Rotate tokens regularly** - Generate new tokens periodically
5. **Use dry-run first** - Always preview deletions before executing

## CI/CD Integration

### GitHub Actions

```yaml
name: Cleanup Docker Hub

on:
  schedule:
    - cron: '0 2 * * 0'  # Weekly on Sunday at 2 AM
  workflow_dispatch:

jobs:
  cleanup:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -e .
      
      - name: Run cleanup
        env:
          DOCKERHUB_USERNAME: ${{ secrets.DOCKERHUB_USERNAME }}
          DOCKERHUB_TOKEN: ${{ secrets.DOCKERHUB_TOKEN }}
          DOCKERHUB_REPO: ${{ secrets.DOCKERHUB_REPO }}
        run: dockerhub-cleanup --yes
```

### GitLab CI

```yaml
cleanup-dockerhub:
  image: python:3.10
  script:
    - pip install -r requirements.txt
    - pip install -e .
    - dockerhub-cleanup --yes
  only:
    - schedules
  variables:
    DOCKERHUB_USERNAME: $DOCKERHUB_USERNAME
    DOCKERHUB_TOKEN: $DOCKERHUB_TOKEN
    DOCKERHUB_REPO: $DOCKERHUB_REPO
```

## Troubleshooting

### "Authentication failed"

- Verify your username and token are correct
- Ensure the token has Read & Delete permissions
- Check if the token has expired

### "Repository not found"

- Verify the repository format is `username/repository`
- Ensure you have access to the repository
- Check for typos in the repository name

### "No tags found"

- The repository might be empty
- You might not have permission to view tags

### Import errors

```bash
pip install --upgrade -r requirements.txt
```

## Known Limitations

### Untagged Images (Dangling Manifests)

**This tool can only delete tagged images.** Docker Hub's public API does not expose untagged image manifests, which means they cannot be listed or deleted programmatically.

#### What are untagged images?

Untagged images (also called "dangling manifests") are image layers that no longer have a tag pointing to them. They are created when:

- You push a new image with an existing tag name (the old manifest becomes untagged)
- You delete a tag through the API or Docker Hub web interface
- You overwrite tags during CI/CD deployments

#### Why can't this tool delete them?

Docker Hub's `/v2/repositories/{repo}/tags` API endpoint only returns **tagged** images. There is no public API endpoint to:
- List untagged manifests
- Delete untagged manifests
- Trigger garbage collection

This is a known limitation of Docker Hub's hosted service.

#### What happens to untagged images?

Docker Hub has an internal garbage collection process that eventually cleans up untagged images. However:
- This process is **not user-controlled**
- It's **not immediate** (can take hours or days)
- There's **no documented retention policy**
- Storage may not be reclaimed right away even after deleting tags

#### Workarounds

1. **Wait for Docker Hub's garbage collection**: This is currently the only option for Docker Hub users
2. **Use a self-hosted registry**: Private Docker registries give you full control over garbage collection via the `registry garbage-collect` command
3. **Monitor Docker's updates**: Docker is reportedly working on providing better tools for managing untagged images

#### Related Resources

- [Docker Hub API Documentation](https://docs.docker.com/docker-hub/api/latest/)
- [Docker Registry Garbage Collection](https://docs.docker.com/registry/garbage-collection/)


## Example Output

```
2025-11-28 13:56:07 - INFO     - Docker Hub Cleanup Tool v1.0.0
2025-11-28 13:56:07 - INFO     - Repository: eddiegulay/myapp
2025-11-28 13:56:08 - INFO     - Fetching tags from repository: eddiegulay/myapp
2025-11-28 13:56:09 - INFO     - Total tags found: 15
2025-11-28 13:56:09 - INFO     - Keeping tag: v2.1.0

============================================================
DELETION PREVIEW
============================================================
Total tags found:     15
Tag to keep:          v2.1.0
Tags to be deleted:   14
============================================================

⚠️  WARNING: This action cannot be undone!

Proceed with deletion? [y/N]: y

2025-11-28 13:56:15 - INFO     - Starting cleanup...
2025-11-28 13:56:15 - INFO     - Deleting tag: v2.0.0
2025-11-28 13:56:16 - INFO     - Deleting tag: v1.9.0
...

============================================================
CLEANUP SUMMARY
============================================================
Total tags:           15
Tag kept:             v2.1.0
Tags deleted:         14
Failed deletions:     0
============================================================

2025-11-28 13:56:25 - INFO     - Cleanup complete!
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License.

## Author

**Eddie Gulay**

---

**If this tool saved you time and money, consider giving it a star!**
