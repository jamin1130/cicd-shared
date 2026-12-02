# CI/CD 共享构件库

这个站点演示把 CI/CD 逻辑从复制粘贴 YAML 演进为版本化共享库之后的用法。

库里有三类构件：

- 可复用工作流：`python-ci`、`docker-publish`、`deploy-local`。调用方通过 `uses:` 复用整条 job。
- 复合 action：`setup-python-env`、`job-summary`、`wait-for-http`。在调用方的 job 里按 step 复用。
- 自定义 action：`hello-js`（Node）和 `hello-docker`（容器）。

本库在 GitHub 托管 runner 上自测：`.github/workflows/ci.yml` 用 `uses: ./.github/workflows/python-ci.yml` 调用自己的可复用工作流，并逐个执行 action。调用方的金丝雀在另一个仓库里用 `@v1` 调用同一批构件。

## 从这里开始

- [快速开始：在一个仓库里调用共享库](quickstart.md)
- 完整的输入、secret、输出表在仓库根目录的 `README.md`

## 版本策略

- `v1.0.0`：不可变的语义化版本 tag。
- `v1`：滑动主版本 tag，每次发布 `vX.Y.Z` 后由 `release.yml` 强制移动。
- `<commit sha>`：最严格的固定方式，适合生产仓库。

`v1` 方便，但上游可以重写。供应链要求高时固定完整 SHA，并让 Dependabot 开 PR 更新。
