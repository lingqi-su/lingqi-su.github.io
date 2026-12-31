# Lingqi Su · 苏灵奇

**[Academic website](https://lingqi-su.github.io/) · [中文主页](https://lingqi-su.github.io/zh/) · [Deutsche Website](https://lingqi-su.github.io/de/)**

Assistant Professor, Sino-German College of Applied Sciences, Tongji University

同济大学中德工程学院助理教授

My research focuses on the planning and operation of energy systems in buildings and districts, particularly energy storage, heating and cooling networks, and demand response.

| English | 中文 | Deutsch |
| --- | --- | --- |
| [Publications](https://lingqi-su.github.io/publications/#papers) | [论文](https://lingqi-su.github.io/zh/publications/#papers) | [Publikationen](https://lingqi-su.github.io/de/publications/#papers) |
| [Projects](https://lingqi-su.github.io/publications/#projects) | [项目](https://lingqi-su.github.io/zh/publications/#projects) | [Projekte](https://lingqi-su.github.io/de/publications/#projects) |
| [Teaching](https://lingqi-su.github.io/teaching/) | [教学](https://lingqi-su.github.io/zh/teaching/) | [Lehre](https://lingqi-su.github.io/de/teaching/) |
| [CV](https://lingqi-su.github.io/cv/) | [简历](https://lingqi-su.github.io/zh/cv/) | [Lebenslauf](https://lingqi-su.github.io/de/cv/) |

## 更新网站

主页由 Jekyll 生成，托管在 GitHub Pages。三个语言版本共用论文、项目和课程数据。首页「近期动态」按时间自动选取最近六条论文和项目消息，无需另外编辑首页。

| 要更新的内容 | 修改位置 |
| --- | --- |
| 个人简介、教育与工作经历、学术服务 | [中文](_data/i18n/zh.yml) · [English](_data/i18n/en.yml) · [Deutsch](_data/i18n/de.yml) |
| 邮箱、学术主页与照片 | [联系方式](_data/profile.yml) · [头像](images/profile.jpg)，使用 2∶3 竖版照片 |
| 论文、通讯作者及摘要 | [论文记录](_publications/) · [中德文简介](_data/summaries.yml) |
| 项目、资助单位及获批时间 | [项目列表](_data/projects.yml)，填写 `awarded` 后参与首页动态排序 |
| 课程及资料下载 | [课程列表](_data/courses.yml)，在对应课程的 `materials` 下添加链接 |

### 新增论文

在仓库根目录运行 `python scripts/sync.py` 预览新论文。核对作者和 DOI 后，加 `--apply` 写入本地。手工添加论文时，运行 `python scripts/localize.py` 生成中、德文详情页入口。已录用论文正式发表后，更新原记录并保留 `permalink`，已有链接就能继续使用。

[定时维护](https://github.com/lingqi-su/lingqi-su.github.io/actions/workflows/maintenance.yml)安排在每周一北京时间 11:00。发现新论文后可下载 `review-papers` 审阅，候选记录不会自动发布。

### 本地预览与发布

首次配置可参照[维护工作流](.github/workflows/maintenance.yml)使用 Ruby 3.1、Bundler 和 Python 3.12。在仓库根目录运行以下命令，随后打开[本地中文首页](http://127.0.0.1:4178/zh/)。

```powershell
bundle install
python -m pip install requests PyYAML
bundle exec jekyll serve --config _config.yml,_config.dev.yml --host 127.0.0.1 --port 4178
```

停止预览后，运行以下检查。

```powershell
python -m unittest discover -s tests
python scripts/localize.py --check
bundle exec jekyll build
python scripts/check_site.py
```

将确认可公开的源文件提交并推送到 `master` 后，GitHub Pages 会重新构建网站。可在 [Actions](https://github.com/lingqi-su/lingqi-su.github.io/actions) 查看发布结果。`_site/` 是生成目录，无需提交。分享主页时使用上方固定网址即可。

[维护手册](docs/maintenance.md)包含单篇 DOI 导入、共同通讯作者标注、课程资料示例及自动审阅配置。

---

Based on [Academic Pages](https://github.com/academicpages/academicpages.github.io) and [Minimal Mistakes](https://github.com/mmistakes/minimal-mistakes). See [LICENSE](LICENSE).
