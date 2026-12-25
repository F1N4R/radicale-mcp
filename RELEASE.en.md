# Docker images and GitHub releases

**English** · [Deutsch](RELEASE.md) · [Overview](README.md)

## Run a published image

On Linux/AMD64, replace `build: .` under `mcp` in your installed compose.yaml with `image: ghcr.io/f1n4r/radicale-mcp:v1.0.0`. Keep the remaining settings. For a private package, sign in to GHCR before pulling.

```bash
docker compose --profile tunnel pull mcp
docker compose --profile tunnel up -d --force-recreate --no-build --wait
docker compose --profile tunnel ps
```

To upgrade, change the version tag and repeat the commands. To roll back, restore the previous tag. Save local Compose edits before pulling repository updates.

## Publish a new version

A commit alone does not publish an image. The repository and package have separate visibility settings.

1. Open [Actions → Release](https://github.com/F1N4R/radicale-mcp/actions/workflows/release.yml) and select **Run workflow**. Enable Actions in the repository if needed.
2. Select **main** and enter a new, unused stable version such as `v1.0.1`. The first release `v1.0.0` already exists. Use increasing versions because each successful push moves `latest`.
3. The workflow tests Python and starts the MCP container with test settings. The publish job builds the Linux/AMD64 image, pushes the version tag and `latest`, verifies both manifests and creates the Git tag and [GitHub release](https://github.com/F1N4R/radicale-mcp/releases). Its temporary GITHUB_TOKEN needs packages:write and contents:write. Do not supply calendar credentials or tunnel keys.
4. For anonymous pulls, open [Packages](https://github.com/F1N4R?tab=packages), select radicale-mcp and choose **Package settings → Change visibility → Public**. This change is permanent. Keep the package private if you require authentication.

If only release creation fails, check the image, commit and existing tags first. Use **Releases → Draft a new release** for that exact commit. Do not overwrite published tags.

[GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) · [GitHub CLI release command](https://cli.github.com/manual/gh_release_create)
