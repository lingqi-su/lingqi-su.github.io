# 个人主页维护

新版使用 Jekyll 3.9，主站地址不变。请在仓库根目录运行下面的命令。预览服务只监听本机。

## 本地预览

```powershell
bundle check
bundle exec jekyll serve --config _config.yml,_config.dev.yml --host 127.0.0.1 --port 4178
```

访问 [本地首页](http://127.0.0.1:4178/)。修改全站配置后重启预览。新机器需要 Ruby 3.1 和 Bundler，首次使用先执行 `bundle install`。如果 4178 已在预览，直接打开即可。

## 内容入口

| 修改项 | 文件 |
| --- | --- |
| 邮箱和学术主页链接 | `_data/profile.yml` |
| 导航、个人简介、经历、专利、软件、学术服务及论文主题 | `_data/i18n/` 下的 `en.yml`、`zh.yml` 和 `de.yml` |
| 项目 | `_data/projects.yml`，学术成果页按文件顺序展示项目。浦江项目和青年人才支撑计划只写计划名称，不录入课题题目。新增项目放在最前，保留原有项目的 `id` 以免链接失效 |
| 讲授课程及资料 | `_data/courses.yml`，每门课程共用一个固定标识和一份资料清单 |
| 论文与主题 | `_publications/*.md`，每篇一份，摘要写在前置数据之后。主题标识见 `_data/research.yml` |
| 中文、德文论文简介 | `_data/summaries.yml`，按论文标识填写，缺少译文时沿用原文 |
| 页面结构与排版 | `_layouts/academic.html`、`_includes/` 和 `assets/css/` 下的 academic、subpages、languages、lists 样式表 |

中文为默认语言，中文、英文和德文首页分别位于 `/`、`/en/` 和 `/de/`。旧的 `/zh/` 链接仍可使用，跳转时保留项目和课程锚点。三个版本共用论文和项目数据。学术成果页分为论文（#papers）和项目（#projects）两个标签页。简历提供对应入口，原 /research/ 链接自动转到同语言的项目部分。历史模板和旧简历附件已排除出构建，`_site/` 由 Jekyll 生成。

首页「近期动态」按时间倒序显示最近六条论文和项目获批消息，无需单独维护动态列表。

项目列表在题名下显示 `funder`。填写中文名和英文名，只有在查到正式德文名称时才填写 `de.funder`，否则德文页面自动沿用英文名。可用各语言的 `funder_label` 单独标明共同设立单位等角色。

- 论文按 `date` 排序，`status: accepted` 表示已录用。三语首页、论文列表和详情页统一使用 `title` 原题。题名语言默认为英语，中文原题标记 `title_lang: zh-CN`。仅知年份时设置 `news_year_only: true`。不希望某篇论文出现在动态中时设置 `hide_update: true`。
- 项目按 `awarded` 记录正式获批或入选时间，例如 `'2026-08'` 或 `'2026'`。没有可靠日期时省略该字段，项目仍在学术成果页的项目列表展示。请勿用执行起始月代替获批月。各语言的 `short` 用于显示计划简称，`label` 可将默认的「项目获批」改为「入选」。

## 添加课程资料

课程名旁的链接可直接定位到该课程，例如 `/teaching/#course-automatic-control`。在 `_data/courses.yml` 中将对应课程的 `materials: []` 替换为以下格式，保留两格缩进。每份资料只需填写一次网址，三种语言共用。可使用公开的 HTTPS 网址，或将可公开的文件放在 `assets/courses/` 下并填写站内路径。

```yaml
  materials:
    - url: /assets/courses/automatic-control/syllabus.pdf
      label: {zh: 教学大纲, en: Syllabus, de: Lehrplan}
```

文件已放入对应路径后再添加链接。没有资料时保留空列表，网页只显示课程名和定位链接。

## 论文导入

```powershell
python -m pip install requests PyYAML
python scripts/sync.py
python scripts/sync.py --apply
python scripts/add_paper.py 10.3390/buildings16224569
```

同步默认只预览。加 `--apply` 才会在本地写入新记录，来源异常时暂停写入。自动发现使用公开 ORCID 和 OpenAlex，再按 DOI 查询 Crossref。只有 ORCID 记录、作者身份、研究领域和文献类型等检查都通过才自动生成。已知误收记录由 `FALSE_POSITIVES` 过滤。待核条目保留在日志中。

单篇导入示例使用已有 DOI，正常结果应提示重复。换成已确认归属的新 DOI，预览正确后给该命令加 `--apply`。同名作者必须核实单位及合作者。无 DOI、作者名缩写或录用待刊的论文可参照现有记录手工添加。

- `year` 用卷期年或会议年，`date` 用于排序。仅知年份时使用该年 1 月 1 日占位，不把占位日展示为正式发表日期。
- `topics` 可多选 district、storage、ai、windows。导入后核对主题、作者和卷期。按论文原文填写 `corresponding_authors`，例如 `corresponding_authors: [Jie Shi, Fei Guo]`。姓名须与 `authors` 中的拼写一致，未注明时省略此字段。页面会在各通讯作者姓名后加星号，复制的引用和 BibTeX 不带星号。
- 已录用文献用 `status: accepted`。正式刊发后在原文件更新状态、日期、DOI 和卷期，保留 `permalink`。自动同步不会覆盖已有记录。
- 会议论文尚无确切出版信息时，可同时填写 `kind: conference` 和 `status: conference`，首页仅显示「会议论文」和会议名称。
- `source_url` 可用于无 DOI 成果。仅在可公开时提供 `pdf_url` 或 `code_url`。CV 仅提供网页。

使用上述脚本导入时会一并生成英、德文详情页入口和旧中文链接的跳转页。手工添加论文或从审阅包复制论文后，运行 `python scripts/localize.py` 补齐入口。生成的 `_pages/en/publication/`、`_pages/de/publication/` 和 `_pages/zh/publication/` 文件应和论文一起保存。论文原题、作者与引用信息始终共用同一份记录。

## 检查与定时维护

```powershell
python -m unittest discover -s tests
python scripts/localize.py --check
bundle exec jekyll build
python scripts/check_site.py
python scripts/check_site.py --external
```

站内断链、缺页和简历 PDF 会使检查失败。外网限流或拒绝自动访问会输出警告，可结合 DOI 重定向及出版信息复核。

`.github/workflows/maintenance.yml` 在进入默认分支且启用 Actions 后，每周一北京时间 11:00 运行，也可在 Actions 中手动触发。检查运行摘要中的 review 和错误。发现新文献时下载 review-papers 并核对。若需自动建审阅 PR，可将仓库变量 `ENABLE_PAPER_PRS` 设为 `true` 并允许 Actions 创建 PR。默认不建 PR，不自动合并或部署。已打开的自动 PR 需要先处理，后续运行才会新建。公共仓库长期无活动可能停用定时运行。
