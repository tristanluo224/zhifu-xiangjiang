# 从认领任务到合并

1. 在 [Issues](https://github.com/tristanluo224/zhifu-xiangjiang/issues) 打开对应任务，留言确认模块、计划交付时间和阻塞点。有[看板](https://github.com/users/tristanluo224/projects/1)权限时把卡片从「待开始」拖到「进行中」。
2. 读 [协作规则](AGENTS.md)、[分工](docs/04_TEAM.md) 与 [接口草案](SPEC.md)。只改自己的文件，跨模块改动先和对应负责人沟通。
3. 在项目根目录运行 `git status`。若有未保存的改动，先妥善保存。以下以 A 模块为例，按自己的任务替换分支名和文件名。

```sh
git switch main
git pull --ff-only
git switch -c feature/1-risk-mock
```

完成一项改动并自测后，逐个选择要提交的文件。

```sh
git add -- schemas.py tests/test_agent.py
git diff --cached
git commit -m "A 模块增加 Mock 结果校验，关联 #1"
git push -u origin HEAD
```

4. 打开仓库的 **Compare & pull request**，目标选 `main`，填写自测命令和结果，关联任务。未完成时用草稿 PR。
5. 卡片移到「待验收」。由上下游复核、D 组织集成，通过后合并并关闭对应任务，核对「已完成」。只完成部分时继续保留任务。
6. 模块交付附一页 README、运行或数据验证步骤和一段可演示的讲解。记录外部模型、依赖、数据来源与贡献。截图、日志和提交记录只用虚构数据，密钥留在本地。
