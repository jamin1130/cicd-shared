# cicd-shared

可复用的 GitHub Actions 构件库，给其他仓库通过 `uses:` 调用。内容只有通用示例，没有公司数据。

- 可复用工作流：`.github/workflows/python-ci.yml`、`docker-publish.yml`、`deploy-local.yml`，以及本库自己的发版工作流 `release.yml`。
- 复合 action：`actions/setup-python-env`、`actions/job-summary`、`actions/wait-for-http`。
- JavaScript action：`actions/hello-js`（无 npm 依赖）。
- Docker 容器 action：`actions/hello-docker`。
- 自测：`.github/workflows/ci.yml` 在托管 runner 上通过 `uses: ./.github/workflows/...` 调用本库工作流，并逐个执行 action。
- 示例工程：`example/`，供 `python-ci` 和 `docker-publish` 自测使用。

## 版本与固定

本库用语义化 tag 发版。`release.yml` 在推送 `vX.Y.Z` tag 时创建 release，并把主版本 tag `v1` 强制移动到同一提交。

```bash
git tag -a v1.1.0 -m "v1.1.0"
git push origin v1.1.0     # release.yml 创建 release，并把 v1 移到 v1.1.0
```

调用方有两种固定方式。二选一，不要混用。

| 写法 | 例子 | 优点 | 风险 |
|---|---|---|---|
| 移动主版本 tag | `@v1` | 自动拿到修复和新增输入，升级无感 | tag 可以被重写，上游账号被入侵时会把恶意提交带进来 |
| 完整 commit SHA | `@2a39bcff78b189a5800d31cfcf0205c7a3e8381e` | 内容不可变，供应链可审计 | 升级要手动改，或依赖 Dependabot 开 PR |

`v1` 是滑动 tag，`v1.0.0` 是固定 tag，完整 SHA 最严格。生产仓库优先固定 SHA，用注释记下对应版本：`@<sha> # v1.0.0`。

Dependabot 的 `github-actions` 生态会检查工作流里的 `uses:`，既更新普通 action，也更新可复用工作流的引用。调用方仓库加这个配置即可：

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
```

## 调用位置与权限

| 场景 | 写法 |
|---|---|
| 同仓库工作流 | `uses: ./.github/workflows/python-ci.yml`，取调用方同一提交 |
| 同仓库 action | `uses: ./.github/actions/job-summary` |
| 跨仓库工作流 | `uses: OWNER/cicd-shared/.github/workflows/python-ci.yml@v1` |
| 跨仓库 action | `uses: OWNER/cicd-shared/actions/job-summary@v1` |

- 可复用工作流必须放在 `.github/workflows/` 根目录，不支持子目录。
- 调用方 job 的 `permissions:` 是上限。被调工作流申请的权限取交集，不能通过被调工作流提权。
- 被调工作流在调用方仓库的检出目录里运行。它里面的 `./...` 指向调用方的 workspace，所以本库的工作流把步骤内联，而不是调用本库自己的复合 action。
- 公开仓库跨仓库调用不需要额外设置。私有共享库要在共享库仓库设置里允许访问：`Settings -> Actions -> General -> Access`，或 API `PUT /repos/OWNER/cicd-shared/actions/permissions/access`，body `{"access_level":"user"}`（同账号仓库）或 `organization`。默认是 `none`，跨仓库调用会失败。公开仓库查这个接口返回 HTTP 422 `Access policy only applies to internal and private repositories`，这是正常的。

## 可复用工作流

### python-ci.yml

lint、测试矩阵、构建 sdist + wheel + SHA256SUMS，并上传为一个 artifact。

```yaml
jobs:
  ci:
    uses: OWNER/cicd-shared/.github/workflows/python-ci.yml@v1
    permissions:
      contents: read
    with:
      runs-on: '["ubuntu-latest"]'
      python-versions: '["3.10", "3.12"]'
      install-command: pip install -r requirements-dev.txt -e .
      cache-dependency-path: requirements-dev.txt
      artifact-name: dist
```

| 输入 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `runs-on` | string | `'["ubuntu-latest"]'` | runner 标签的 JSON 数组，调用方决定托管或自托管 |
| `python-versions` | string | `'["3.12"]'` | Python 版本 JSON 数组，第一个版本跑 lint 和 build |
| `working-directory` | string | `"."` | 项目在调用方仓库里的目录 |
| `install-command` | string | `pip install -r requirements-dev.txt -e .` | 安装命令，空字符串跳过 |
| `cache-dependency-path` | string | `""` | pip 缓存 key 文件，相对仓库根目录，空字符串禁用缓存 |
| `lint-command` | string | `ruff check . && ruff format --check .` | 空字符串跳过 lint job |
| `test-command` | string | `pytest -q` | 每个矩阵分支执行的测试命令 |
| `build` | boolean | `true` | 是否构建并上传 artifact |
| `artifact-name` | string | `dist` | artifact 名，调用 run 内唯一 |
| `retention-days` | number | `7` | artifact 保留天数 |

| 输出 | 说明 |
|---|---|
| `artifact-name` | 上传的 artifact 名，`build: false` 时为空 |
| `artifact-id` | artifact ID，可给 download-artifact 的 `artifact-ids` |
| `version` | 从 wheel 文件名解析出的版本号 |

### docker-publish.yml

buildx 构建镜像并推送到 GHCR（默认）。调用 job 必须授予 `packages: write`：被调 job 静态声明了这个权限，即使 `push: false` 也要给，否则 run 在启动阶段 `startup_failure`，没有 job 日志。

```yaml
jobs:
  image:
    uses: OWNER/cicd-shared/.github/workflows/docker-publish.yml@v1
    permissions:
      contents: read
      packages: write
    with:
      runs-on: '["ubuntu-latest"]'
      image: ghcr.io/OWNER/my-app
      push: true
```

| 输入 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `runs-on` | string | `'["ubuntu-latest"]'` | 需要 Docker 的 runner 标签 JSON |
| `image` | string | `""` | 不带 tag 的镜像名，空则 `ghcr.io/<调用方仓库>`，自动转小写 |
| `context` | string | `"."` | 构建上下文目录 |
| `file` | string | `""` | Dockerfile 路径，空则 `<context>/Dockerfile` |
| `build-args` | string | `""` | 换行分隔的 `KEY=value`，总会附加 `GIT_SHA=<sha>` |
| `push` | boolean | `true` | false 只构建不推送，适合 PR |
| `registry` | string | `ghcr.io` | 登录的 registry |
| `gha-cache` | boolean | `true` | 用 GitHub Actions cache 做 buildx 层缓存 |

| secret | 必填 | 说明 |
|---|---|---|
| `registry-username` | 否 | registry 用户名，默认 `github.actor` |
| `registry-password` | 否 | registry 密码/token，默认调用方的 `github.token` |

| 输出 | 说明 |
|---|---|
| `image` | 构建的镜像名 |
| `digest` | 镜像 manifest digest（`sha256:...`） |
| `tags` | 换行分隔的完整 tag 列表 |

### deploy-local.yml

下载 artifact、校验 SHA256SUMS、在指定 runner 上执行调用方的部署命令、可选 HTTP/命令冒烟检查、失败时可选回滚。

```yaml
jobs:
  deploy:
    uses: OWNER/cicd-shared/.github/workflows/deploy-local.yml@v1
    permissions:
      contents: read
      actions: read
    with:
      environment: staging
      runs-on: '["self-hosted", "linux", "x64"]'
      artifact-name: dist
      artifact-run-id: ${{ github.run_id }}
      deploy-command: ./deploy/release.sh
      smoke-url: https://staging.example.com/health
      smoke-expect-body: ok
      rollback-command: ./deploy/rollback.sh
    secrets:
      deploy-token: ${{ secrets.DEMO_DEPLOY_TOKEN }}
```

| 输入 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `environment` | string | 必填 | GitHub environment 名，环境级 secret 和审批规则在这里生效 |
| `runs-on` | string | `'["ubuntu-latest"]'` | 部署目标 runner 标签 JSON |
| `artifact-name` | string | `dist` | 要部署的 artifact |
| `artifact-run-id` | string | `""` | 上传 artifact 的 run id，空则当前 run |
| `deploy-command` | string | 必填 | 在调用方检出目录执行，环境里有 `DEPLOY_ENV`、`DEPLOY_SHA`、`ARTIFACT_DIR`、`DEPLOY_TOKEN` |
| `smoke-url` | string | `""` | 部署后轮询到 200 的 URL，空则跳过 |
| `smoke-expect-body` | string | `""` | 响应 body 必须包含的文本 |
| `smoke-timeout-seconds` | number | `30` | 冒烟轮询超时 |
| `smoke-command` | string | `""` | 额外冒烟命令，环境同 `deploy-command` |
| `rollback-command` | string | `""` | 部署或冒烟失败时执行，执行后 job 仍然失败 |
| `sha` | string | `""` | 部署的提交，空则调用方的 `github.sha` |

| secret | 必填 | 说明 |
|---|---|---|
| `deploy-token` | 否 | 以 `DEPLOY_TOKEN` 传给两条命令 |

| 输出 | 说明 |
|---|---|
| `deployed-sha` | 实际部署的提交 |
| `rolled-back` | 回滚命令是否执行成功 |

### release.yml

本库的发版工作流，不供外部调用。

- `push` 语义化 tag `vX.Y.Z`：创建 release，上传 `cicd-shared-vX.Y.Z.zip` 源码包，并把 `v1` 强制移动到该提交。
- `workflow_dispatch` 指定已有 tag：只重建 release 和资产，不移动主版本 tag，避免误把 `v1` 指回旧版本。
- 开启 tag protection 后 `v1` 的强制移动会失败。这是有意的取舍：受保护的滑动 tag 必须由人或独立凭据来移动。

## Action

### setup-python-env

安装 Python，可选启用 pip 缓存并执行安装命令。

| 输入 | 默认值 | 说明 |
|---|---|---|
| `python-version` | `"3.12"` | 传给 `actions/setup-python` |
| `cache-dependency-path` | `""` | 缓存 key 文件，空则禁用缓存 |
| `install-command` | `""` | 安装命令，空则跳过 |
| `working-directory` | `"."` | 安装命令的工作目录 |

| 输出 | 说明 |
|---|---|
| `python-version` | 实际安装的 Python 版本 |
| `cache-hit` | 缓存是否命中 |

### job-summary

把 `cell | cell` 形式的行写成 Markdown 表格，追加到 job summary。

| 输入 | 默认值 | 说明 |
|---|---|---|
| `title` | `""` | 表格上方的标题，空则不写 |
| `columns` | `Item / Value` | 表头，用竖线分隔单元格 |
| `rows` | 必填 | 每行一条，用竖线分隔单元格 |

| 输出 | 说明 |
|---|---|
| `markdown` | 追加到 summary 的 Markdown |

### wait-for-http

轮询 URL，直到状态码（和可选 body 文本）符合预期，超时失败。

| 输入 | 默认值 | 说明 |
|---|---|---|
| `url` | 必填 | 轮询地址 |
| `timeout-seconds` | `"30"` | 超时 |
| `interval-seconds` | `"2"` | 间隔 |
| `expect-status` | `"200"` | 视为就绪的状态码 |
| `expect-body` | `""` | body 必须包含的文本，空则不检查 |

| 输出 | 说明 |
|---|---|
| `status` | 最后一次 HTTP 状态码，连接失败为 `000` |
| `attempts` | 尝试次数 |

### hello-js

无依赖的 JavaScript action，演示 `main`/`post`、`INPUT_*`、`GITHUB_OUTPUT`、`GITHUB_STATE`。`runs.using: node24`。

| 输入 | 默认值 | 说明 |
|---|---|---|
| `who-to-greet` | `World` | 问候对象 |

| 输出 | 说明 |
|---|---|
| `greeting` | 问候语 |
| `node-version` | runner 使用的 Node 版本 |

### hello-docker

Docker 容器 action，`runs.using: docker`，只能在 Linux runner 上运行。容器里的 `/entrypoint.sh` 读取参数并写 `GITHUB_OUTPUT`。

| 输入 | 默认值 | 说明 |
|---|---|---|
| `who-to-greet` | `World` | 问候对象 |

| 输出 | 说明 |
|---|---|
| `greeting` | 问候语 |
| `os` | 容器内的 `PRETTY_NAME` |

## 本库自测

`.github/workflows/ci.yml` 推送到 `main` 或手动触发：

- `lint`：actionlint 检查全部工作流。
- `python`：`uses: ./.github/workflows/python-ci.yml` 跑 `example/`。
- `deploy`：`uses: ./.github/workflows/deploy-local.yml` 部署上一个 job 产出的 artifact。
- `docker`：`uses: ./.github/workflows/docker-publish.yml`，`push: false`。
- `actions`：逐个执行 5 个 action 并断言输出。

## 文档站

`docs/index.md` 和 `docs/quickstart.md` 是给 GitHub Pages 的页面内容，可直接用 Pages 部署。
