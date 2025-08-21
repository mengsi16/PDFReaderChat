# 项目文档处理流程深度解析：PDF 与 Word 文档

本文档旨在深入探讨项目中如何处理用户上传的 PDF 和 Word 文档，特别是如何将这些复杂的文档格式转换为适合非多模态大语言模型（LLM）进行后续处理的格式。我们将详细分析其处理策略、代码实现、数据流以及对多模态能力的应用。

## 核心目标：文档到 Markdown 的统一转换

项目处理 PDF 和 Word 文档的核心目标是将这些格式统一转换为 **Markdown**。这一设计的目的是：

- **简化下游处理**：Markdown 作为一种纯文本格式，结构简单，易于解析，极大地降低了后续任务（如文本分割、问答对生成、数据微调）的复杂性。
- **兼容非多模态模型**：大多数大语言模型（尤其是早期的或非多模态版本）的核心能力在于处理文本。将文档转换为 Markdown，使得这些模型可以无障碍地理解和处理文档内容。
- **保留关键语义**：Markdown 格式能够较好地保留原始文档的标题、列表、引用等语义结构，这对于模型理解上下文至关重要。

## 数据流转示意图

整个处理流程可以概括为以下几个步骤：

```mermaid
graph TD
    A[用户上传文件 <br/> (PDF, DOCX)] --> B{文件类型判断};
    B --> |PDF| C{PDF 处理策略选择};
    B --> |DOCX| D[DOCX 转 Markdown];
    C --> |'default' 策略| E[文本提取 (pdf2md)];
    C --> |'vision' 策略| F[页面转图片 + 多模态 LLM (pdf2md-js)];
    C --> |'mineru' 策略| G[外部 OCR 服务 (MinerU API)];
    D --> H[统一格式<br/>(Markdown)];
    E --> H;
    F --> H;
    G --> H;
    H --> I[文本分割];
    I --> J[下游 LLM 任务 <br/> (生成问答、分析等)];
```

## PDF 处理深度解析

项目提供了一个灵活的 PDF 处理框架，允许用户根据 PDF 的具体类型和需求选择不同的处理策略。所有策略的入口函数是 `processPdf`。

**入口文件**: `lib/file/file-process/pdf/index.js`
```javascript
export async function processPdf(strategy = 'default', projectId, fileName, options = {}) {
  switch (strategy.toLowerCase()) {
    case 'default':
      return await defaultProcessing(projectId, fileName, options);
    case 'mineru':
      return await minerUProcessing(projectId, fileName, options);
    case 'vision':
      return await visionProcessing(projectId, fileName, options);
    default:
      throw new Error(`unsupported PDF processing strategy: ${strategy}`);
  }
}
```

### 策略一：`default` - 纯文本提取

这是最基础、最高效的策略，适用于内容主要是文本的 PDF 文档。

-   **核心库**：`@opendocsg/pdf2md`
-   **原理**：此库直接解析 PDF 文件内部的文本层，提取出文字内容，并尽力保留其结构，然后转换为 Markdown 格式。
-   **优点**：速度快，资源消耗低，不依赖外部服务或昂贵的 LLM。
-   **缺点**：**完全无法处理图片和扫描件**。如果 PDF 页面本身是图片，将无法提取任何文本。

**代码实现**: `lib/file/file-process/pdf/default.js`
```javascript
import pdf2md from '@opendocsg/pdf2md';
import fs from 'fs';
import path from 'path';

export async function defaultProcessing(projectId, fileName) {
  // ... 获取文件路径 ...
  const filePath = path.join(projectPath, 'files', fileName);
  const pdfBuffer = fs.readFileSync(filePath);
  const convertName = fileName.replace(/\.([^.]*)$/, '') + '.md';

  try {
    const text = await pdf2md(pdfBuffer);
    const outputFile = path.join(projectPath, 'files', convertName);
    fs.writeFileSync(path.resolve(outputFile), text);
    return { success: true, fileName: convertName };
  } catch (err) {
    // ... 错误处理 ...
  }
}
```

### 策略二：`vision` - 多模态大模型 OCR

此策略专为处理扫描件、图片式 PDF 或包含重要图表的文档而设计，充分利用了多模态大模型的能力。

-   **核心库**：`pdf2md-js`
-   **原理**：
    1.  将 PDF 的每一页渲染成一张图片。
    2.  将图片发送给一个配置好的多模态大模型（如 GPT-4 Vision）。
    3.  通过精心设计的 Prompt，指示模型“阅读”图片内容，并将其转换为结构化的 Markdown 文本。
-   **优点**：能够处理任意类型的 PDF，包括纯图片和扫描件，准确率高，能理解图文混排。
-   **缺点**：处理速度慢，依赖昂贵的外部 LLM API 调用，成本较高。

**代码实现**: `lib/file/file-process/pdf/vision.js`
```javascript
// ...
import convertPrompt from '@/lib/llm/prompts/pdfToMarkdown';
// ...

export async function visionProcessing(projectId, fileName, options = {}) {
  // ... 获取模型配置和路径 ...
  const model = task.vsionModel;

  if (model.type !== 'vision') {
    throw new Error('this model is not a vision model');
  }

  const config = {
    pdfPath: filePath,
    outputDir: path.join(projectPath, 'files'),
    apiKey: model.apiKey,
    model: model.modelId,
    baseUrl: model.endpoint,
    // ...
    prompt: convert(), // 使用预设的 Prompt
    // ...
  };

  const { parsePdf } = await import('pdf2md-js');
  await parsePdf(filePath, config);
  // ...
}
```

### 策略三：`mineru` - 专业 OCR 服务

此策略集成了一个名为 `MinerU` 的第三方商业 OCR 服务，为文档处理提供了另一种专业选择。

-   **核心服务**：`mineru.net` API
-   **原理**：
    1.  调用 MinerU API 获取一个文件上传 URL。
    2.  将 PDF 文件上传至该 URL。
    3.  MinerU 的云端服务会对 PDF 进行深度分析和 OCR 处理，该服务支持表格、公式等复杂结构的识别。
    4.  客户端通过轮询 API 来监控处理状态。
    5.  处理完成后，下载包含 Markdown 结果的 ZIP 压缩包。
-   **优点**：处理效果专业，对复杂版式（如表格、公式）的识别能力强于通用模型。
-   **缺点**：依赖第三方服务，需要单独配置和管理 API Key，可能会产生额外费用。

**代码实现**: `lib/file/file-process/pdf/mineru.js`
```javascript
// ...
const MINERU_API_BASE = 'https://mineru.net/api/v4';
// ...

export async function minerUProcessing(projectId, fileName, options = {}) {
  // ... 获取 API Key ...

  // 1. 获取上传地址
  const urlResponse = await makeHttpRequest(`${MINERU_API_BASE}/file-urls/batch`, {
    // ... 请求配置 ...
    body: JSON.stringify({
      // ...
      files: [{ name: fileName, is_ocr: true, data_id: 'abcd' }]
    })
  });
  
  // 2. 上传文件
  await uploadFile(filePath, uploadUrl);

  // 3. 轮询查询转换状态
  while (true) {
    const resultResponse = await makeHttpRequest(`${MINERU_API_BASE}/extract-results/batch/${batchId}`, {
      // ...
    });

    if (resultResponse.code === 0 && currentState === 'done') {
      const zipUrl = resultResponse.data.extract_result[0].full_zip_url;
      // 4. 下载并解压结果
      await downloadAndExtractZip(zipUrl, savePath, fileName);
      break;
    }
    // ...
  }
  // ...
}
```

## Word 文档（.docx）处理

与 PDF 相比，Word 文档的处理流程相对直接，没有提供多种策略选项。其目标同样是转换为 Markdown。

-   **核心库**：`mammoth` 用于 Docx 转 HTML，`turndown` 用于 HTML 转 Markdown。
-   **原理**：这是一个两步转换过程。首先，`mammoth` 库负责解析 `.docx` 文件的复杂 XML 结构，并将其转换为相对干净的 HTML。然后，`turndown` 服务将这段 HTML 转换为 Markdown。
-   **图片处理**：在当前实现中，**Word 文档中的所有图片都会被忽略**。`mammoth` 的 `convertImage` 选项被配置为返回空文本，从而在转换过程中有效地丢弃了所有图像。

**代码实现**: `lib/file/file-process/get-content.js`
```javascript
import TurndownService from 'turndown';
import mammoth from 'mammoth';

export async function getContent(file) {
  let fileContent;
  let fileName = file.name;

  if (file.name.endsWith('.docx')) {
    const arrayBuffer = await file.arrayBuffer();
    const htmlResult = await mammoth.convertToHtml(
      { arrayBuffer },
      {
        convertImage: image => {
          // 返回一个空文本运行，有效地忽略图像
          return mammoth.docx.paragraph({
            children: [mammoth.docx.textRun({ text: '' })]
          });
        }
      }
    );
    const turndownService = new TurndownService();
    fileContent = turndownService.turndown(htmlResult.value);
    fileName = file.name.replace('.docx', '.md');
  } else {
    // ...
  }
  return { fileContent, fileName };
}
```

## 总结与讨论

### 多模态能力的应用

项目在处理文档时，明确地区分了是否需要多模态能力：
-   **非多模态场景**：对于纯文本的 PDF (`default` 策略) 和 Word 文档，系统采用的是纯文本提取和转换的方案。这是为了在保证效果的前提下，最大化处理效率和降低成本。
-   **多模态场景**：`vision` 策略是专门为利用多模态大模型设计的。它通过 "图片 -> LLM -> 文本" 的方式，赋予了系统处理扫描件和复杂图文混排文档的能力，是整个系统处理非结构化数据的关键。

### 文档中图片的处理方案

-   **PDF 图片**：通过 `vision` 策略可以得到很好的处理，模型会将图片内容理解并转换为文本描述。`mineru` 策略也通过其专业的 OCR 服务处理图片。而 `default` 策略则完全忽略图片。
-   **Word 图片**：当前系统实现会**直接丢弃** Word 文档中的所有图片。如果需要处理 Word 中的图片内容，需要对 `mammoth` 的 `convertImage` 处理函数进行扩展，例如，可以实现将图片保存下来，并生成一个指向该图片的 Markdown 图片标签。

### 未来可扩展方向

-   **Word 图片处理**：可以增强 Word 文档处理能力，将图片提取出来并上传至图床或本地存储，然后在生成的 Markdown 中插入图片链接。
-   **混合策略**：可以设计一种更智能的混合策略，例如，首先尝试用 `default` 策略快速处理，如果发现提取的文本量过少（可能意味着是扫描件），则自动切换到 `vision` 或 `mineru` 策略进行重试。