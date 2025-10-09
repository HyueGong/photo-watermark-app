# photo-watermark-app

Python 桌面应用，用于给图片添加水印（基于 PyQt5）。当前版本已具备：导入图片/文件夹、文本水印实时预览、批量导出为 PNG/JPEG（命名规则可选）、JPEG 质量与缩放可选。


## 目录结构
```
photo-watermark-app/
├── main.py                 # 程序入口
├── core/                   # 核心逻辑
│   └── watermark.py        # 文本水印渲染与导出
├── ui/                     # UI 组件
│   ├── preview.py          # 预览组件（拖拽定位）
│   └── watermark_controls.py # 控制面板（文本、样式、导出）
├── test_photos/            # 示例测试图片
│   ├── 1.jpg
│   ├── 2.jpg
│   ├── 3.png
│   ├── 4.bmp
│   └── 5.tiff
├── utils/                  # 工具函数（预留）
├── templates/              # 水印模板（预留）
├── README.md               # 项目说明
├── environment.yml         # Conda 环境定义
└── .gitignore
```

## 已实现功能
- 导入
  - 单张/多张图片选择，导入文件夹（递归扫描），拖拽文件或文件夹
  - 支持输入格式：JPEG、PNG（含透明）、BMP、TIFF
- 文本水印（实时预览）
  - 多行文本、透明度 0–100
  - 系统字体、字号、粗体、斜体、颜色、阴影
  - 九宫格预设位置；在预览中拖拽任意定位
- 导出
  - 输出为 PNG 或 JPEG，禁止导出到原图所在文件夹
  - 命名规则：原名/自定义前缀/自定义后缀
  - 可选 JPEG 质量（0–100）、可选缩放百分比

## 待办
- 文本描边效果
- 图片水印（PNG 透明、缩放、透明度）
- 旋转角度调节（文本/图片）
- 模板管理（保存/加载/删除/重命名），启动加载默认/上次设置
- 打包发布（macOS/Windows 可执行文件），GitHub Release