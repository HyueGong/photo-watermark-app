# GitHub Release 发布指南

## 📦 准备工作

### 1. 确认文件准备就绪
- ✅ 应用程序已打包：`dist/照片水印工具.app`
- ✅ 发布压缩包已创建：`dist/PhotoWatermark-v1.0-macOS.zip`
- ✅ 用户文档已完成：`dist/README.md`

### 2. 重要文件（需要提交到Git）
```
core/                  # 核心代码
ui/                    # 界面代码
templates/             # 模板文件
main.py                # 主程序
requirements.txt       # 依赖列表
environment.yml        # conda环境
photo-watermark.spec   # PyInstaller配置
README.md              # 项目说明
RELEASE_INFO.md        # 发布信息
```

### 3. 排除文件（不提交）
```
build/                 # 构建临时文件
dist/                  # 打包输出文件
__pycache__/           # Python缓存
.DS_Store              # macOS系统文件
.idea/                 # IDE配置
```

## 🚀 发布步骤

### 步骤1: 提交代码到当前分支
```bash
# 查看当前状态
git status

# 添加所有更改
git add .

# 提交更改
git commit -m "feat: v1.0 release - 完整的照片水印应用

- 实现图片水印添加功能（单张/批量）
- 添加实时预览和拖拽调整
- 实现模板系统
- 优化粗体渲染（支持所有字体）
- 修复预览和导出大小一致性问题
- 配置PyInstaller打包
- 添加用户文档"

# 推送到远程分支
git push origin bugfix
```

### 步骤2: 合并到主分支
```bash
# 切换到主分支
git checkout main

# 拉取最新代码
git pull origin main

# 合并bugfix分支
git merge bugfix

# 推送到远程main分支
git push origin main
```

### 步骤3: 在GitHub上创建Release

#### 方式1：通过GitHub网页（推荐）

1. **访问GitHub仓库**
   - 打开你的仓库页面

2. **创建新Release**
   - 点击右侧的 "Releases" 或 "发布"
   - 点击 "Create a new release" 或 "Draft a new release"

3. **填写Release信息**
   - **Tag version**: `v1.0.0`
   - **Release title**: `v1.0 - Photo Watermark App`
   - **Description**: （复制下面的内容）

```markdown
# Photo Watermark App v1.0

照片水印工具 - macOS版本

## ✨ 功能特性

### 核心功能
- ✅ 图片水印添加（支持单张和批量处理）
- ✅ 实时预览，所见即所得
- ✅ 拖拽调整水印位置
- ✅ 多种字体和样式选择
- ✅ 模板系统，快速复用配置
- ✅ 支持多种图片格式（PNG, JPG, BMP, GIF, WEBP等）

### 特色技术
- 🎯 **通用粗体渲染** - 对所有字体（包括中文）都有效的粗体效果
- 🎯 **预览缩放优化** - 确保预览和导出完全一致
- 🎯 **高质量渲染** - 使用ARGB32格式保证最佳图像质量

### 水印样式
- 字体、字号、颜色自定义
- 粗体、斜体、阴影效果
- 透明度调节
- 多行文本支持

### 批量处理
- 一次处理多张图片
- 自定义输出格式（PNG/JPEG）
- 文件命名规则（保持原名/添加前缀/添加后缀）
- 图片缩放选项

## 💻 系统要求

- **操作系统**: macOS 11.0 或更高版本
- **处理器**: Apple Silicon (M1/M2/M3) 或 Intel
- **内存**: 建议 4GB 或以上
- **磁盘空间**: 约 200MB

## 📥 下载

下载 `PhotoWatermark-v1.0-macOS.zip`（116 MB）

## 🚀 安装和使用

1. **下载并解压** `PhotoWatermark-v1.0-macOS.zip`
2. **双击运行** `照片水印工具.app`
3. **首次运行**（如遇到安全提示）：
   - 右键点击应用程序
   - 选择"打开"
   - 在弹出的对话框中再次点击"打开"

详细使用说明请查看压缩包内的 README.md

## 🔧 开发信息

- **Python**: 3.10.18
- **GUI框架**: PyQt5 5.15.11
- **打包工具**: PyInstaller 6.16.0

## 📝 更新日志

### v1.0 (2025-10-10)
- ✅ 首次发布
- ✅ 完整的图片水印功能
- ✅ 实时预览系统
- ✅ 模板管理功能
- ✅ 批量处理支持
- ✅ 通用粗体渲染技术
- ✅ 预览缩放比例修复
- ✅ macOS应用打包

## 🐛 已知问题

无

## 🤝 反馈

如有问题或建议，请提交 Issue。

---

**Enjoy watermarking! / 祝使用愉快！** 🎉
```

4. **上传文件**
   - 拖拽 `dist/PhotoWatermark-v1.0-macOS.zip` 到 "Attach binaries" 区域
   - 等待上传完成

5. **发布**
   - 确认信息无误
   - 点击 "Publish release" 发布

#### 方式2：使用GitHub CLI（可选）

如果安装了GitHub CLI：

```bash
# 创建tag
git tag -a v1.0.0 -m "Release v1.0.0"

# 推送tag
git push origin v1.0.0

# 创建release并上传文件
gh release create v1.0.0 \
  dist/PhotoWatermark-v1.0-macOS.zip \
  --title "v1.0 - Photo Watermark App" \
  --notes-file RELEASE_NOTES.md
```

### 步骤4: 验证Release

1. 访问GitHub仓库的Releases页面
2. 确认v1.0版本已发布
3. 确认下载文件存在
4. 测试下载链接

## 📋 发布后清单

- [ ] Release已成功创建
- [ ] 压缩包可以正常下载
- [ ] README文档清晰易懂
- [ ] 下载链接有效
- [ ] 分享给用户测试

## 🔗 获取下载链接

发布后，下载链接格式为：
```
https://github.com/<你的用户名>/<仓库名>/releases/download/v1.0.0/PhotoWatermark-v1.0-macOS.zip
```

可以分享这个链接给用户下载。

## 💡 提示

1. **Tag命名**：遵循语义化版本 (Semantic Versioning)
   - 主版本号.次版本号.修订号
   - 例如：v1.0.0, v1.0.1, v1.1.0

2. **Release描述**：
   - 清晰说明新功能
   - 列出系统要求
   - 提供安装说明
   - 包含更新日志

3. **文件命名**：
   - 包含版本号
   - 包含平台信息
   - 例如：`PhotoWatermark-v1.0-macOS.zip`

4. **测试**：
   - 发布前在干净的机器上测试
   - 确保所有功能正常工作
   - 验证文档准确性

## 🎯 下一个版本

准备下一个版本时：
1. 创建新的开发分支
2. 实现新功能
3. 测试并修复bug
4. 更新版本号
5. 重复发布流程

