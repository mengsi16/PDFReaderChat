"""
OCR PDF处理策略
使用OCR技术处理图像PDF和扫描文档
"""

from typing import Dict, Any
import os
try:
    from .base_strategy import ProcessingStrategy
except ImportError:
    from base_strategy import ProcessingStrategy

try:
    import pdf2image
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False


class OCRStrategy(ProcessingStrategy):
    """OCR PDF处理策略"""
    
    def __init__(self):
        super().__init__()
        self.name = "ocr"
        self.description = "使用OCR技术处理图像PDF和扫描文档"
        
        if not OCR_AVAILABLE:
            raise ImportError("OCR依赖库未安装，请运行: pip install pdf2image pytesseract")
    
    async def process(self, file_path: str, config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        使用OCR处理PDF文件
        
        Args:
            file_path: PDF文件路径
            config: 处理配置，可包含:
                - dpi: 图像DPI (默认200)
                - language: OCR语言 (默认'chi_sim+eng')
        
        Returns:
            处理结果
        """
        try:
            if not os.path.exists(file_path):
                return {
                    "success": False,
                    "error": f"文件不存在: {file_path}",
                    "content": "",
                    "metadata": {
                        "file_path": file_path,
                        "strategy": self.name,
                        "page_count": 0
                    }
                }
            
            # 配置参数
            config = config or {}
            dpi = config.get("dpi", 200)
            language = config.get("language", "chi_sim+eng")
            
            # 将PDF转换为图像
            images = pdf2image.convert_from_path(file_path, dpi=dpi)
            page_count = len(images)
            
            text_content = ""
            
            # 对每页进行OCR
            for page_num, image in enumerate(images, 1):
                try:
                    # 使用tesseract进行OCR
                    page_text = pytesseract.image_to_string(image, lang=language)
                    
                    if page_text.strip():
                        text_content += f"\n--- 第{page_num}页 (OCR) ---\n{page_text}\n"
                    else:
                        text_content += f"\n--- 第{page_num}页 (OCR) ---\n[此页面无法识别文本]\n"
                        
                except Exception as e:
                    text_content += f"\n--- 第{page_num}页 (OCR) ---\n[OCR处理失败: {str(e)}]\n"
            
            return {
                "success": True,
                "content": text_content,
                "metadata": {
                    "file_path": file_path,
                    "page_count": page_count,
                    "strategy": self.name,
                    "character_count": len(text_content),
                    "ocr_config": {
                        "dpi": dpi,
                        "language": language
                    }
                }
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"OCR处理失败: {str(e)}",
                "content": "",
                "metadata": {
                    "file_path": file_path,
                    "strategy": self.name,
                    "page_count": 0
                }
            }

if __name__ == '__main__':
    import asyncio
    import pprint

    async def main():
        # --- 测试配置 ---
        # 使用您之前提供的PDF文件路径进行测试
        test_pdf_path = r"E:\PycharmProject\PDFReader\uploads\5d8f3d0f-c6f2-4252-8cf3-aef159a14a20.pdf"
        
        config = {
            "dpi": 200,
            "language": "chi_sim+eng"  # Tesseract OCR语言包, chi_sim是简体中文
        }
        # -----------------
        
        # 提示：确保您已安装Tesseract OCR引擎，并将其路径配置到系统环境变量中。
        # Tesseract下载: https://github.com/tesseract-ocr/tesseract
        # 语言数据包下载: https://github.com/tesseract-ocr/tessdata
        
        print("--- OCRStrategy 测试 ---")
        if not os.path.exists(test_pdf_path):
            print(f"\n错误: 测试文件不存在 -> '{test_pdf_path}'")
            print("请确认文件路径是否正确。")
            return

        print(f"正在处理文件: {test_pdf_path}")
        print("使用配置:")
        pprint.pprint(config)

        try:
            strategy = OCRStrategy()
            result = await strategy.process(test_pdf_path, config)
            
            print("\n--- 处理结果 ---")
            if result["success"]:
                print("处理成功！")
                print("\n元数据:")
                pprint.pprint(result["metadata"])

                content = result.get('content', '')
                char_count = result.get('metadata', {}).get('character_count', 0)

                print(f"\n成功提取内容，总计 {char_count} 个字符。")
                if content.strip():
                    print("\n提取内容（前500个字符）:")
                    print(content.strip()[:500].strip() + "...")
                else:
                    print("\n警告：未能从PDF中提取任何文本内容。")

            else:
                print("处理失败。")
                print(f"错误信息: {result['error']}")
                print("请检查Tesseract OCR是否已正确安装并配置在系统PATH中。")

        except ImportError as e:
            print(f"\n依赖库导入失败: {e}")
        except Exception as e:
            print(f"\n测试过程中发生未知错误: {e}")
        
        print("----------------------")

    # 运行异步主函数
    asyncio.run(main())