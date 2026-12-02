# 快速开始：调用共享库

假设共享库在 `OWNER/cicd-shared`，调用方仓库是 `OWNER/my-app`。

## 1. 调用可复用工作流

```yaml
# .github/workflows/ci.yml
name: ci
on:
  push:
    branches: [main]
  pull_request:
permissions:
  contents: read
jobs:
  ci:
    uses: OWNER/cicd-shared/.github/workflows/python-ci.yml@v1
    with:
      runs-on: '["ubuntu-latest"]'
      python-versions: '["3.10", "3.12"]'
      install-command: pip install -r requirements-dev.txt -e .
      cache-dependency-path: requirements-dev.txt
      artifact-name: dist
```

调用方 job 的 `permissions:` 是权限上限。`python-ci` 只需要 `contents: read`。

## 2. 直接调用库里的 action

```yaml
jobs:
  report:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: OWNER/cicd-shared/actions/job-summary@v1
        with:
          title: build report
          rows: |
            commit | ${{ github.sha }}
            run | ${{ github.run_id }}
```

## 3. 传递 secret

被调工作流不会自动拿到调用方的 secret。两种写法：

```yaml
# 方式一：显式映射，只传需要的
secrets:
  registry-password: ${{ secrets.GHCR_TOKEN }}

# 方式二：继承全部
secrets: inherit
```

## 4. 发版和升级

共享库推送 `v1.1.0` tag 后，`v1` 自动指向它。调用方在下一次运行时就会拿到新版本。要固定，把 `@v1` 换成完整 commit SHA；Dependabot 的 `github-actions` 配置会同时更新 action 和可复用工作流的引用。

## 5. 私有共享库

公开仓库可以直接跨仓库调用。私有共享库默认不允许别的仓库调用，需要把访问级别设为 `user` 或 `organization`：

```bash
gh api -X PUT repos/OWNER/cicd-shared/actions/permissions/access -f access_level=user
```

公开仓库调用这个接口会返回 HTTP 422，因为访问策略只对 private/internal 仓库生效。
