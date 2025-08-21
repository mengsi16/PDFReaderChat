"""
基于pdfplumber的PDF处理策略
提供更好的文本提取质量，特别是对于表格和复杂布局
"""

from typing import Dict, Any
import os
try:
    from .base_strategy import ProcessingStrategy
except ImportError:
    from base_strategy import ProcessingStrategy

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False


class PdfPlumberStrategy(ProcessingStrategy):
    """基于pdfplumber的PDF处理策略"""
    
    def __init__(self):
        super().__init__()
        self.name = "pdfplumber"
        self.description = "使用pdfplumber库进行PDF文本提取，支持表格和复杂布局"
        
        if not PDFPLUMBER_AVAILABLE:
            raise ImportError("pdfplumber库未安装，请运行: pip install pdfplumber")
    
    async def process(self, file_path: str, config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        使用pdfplumber处理PDF文件
        
        Args:
            file_path: PDF文件路径
            config: 处理配置
        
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
            
            text_content = ""
            page_count = 0
            
            # 使用pdfplumber提取文本
            with pdfplumber.open(file_path) as pdf:
                page_count = len(pdf.pages)
                
                for page_num, page in enumerate(pdf.pages, 1):
                    # 提取页面文本
                    page_text = page.extract_text()
                    if page_text:
                        text_content += f"\n--- 第{page_num}页 ---\n{page_text}\n"
                    
                    # 提取表格（如果有）
                    tables = page.extract_tables()
                    if tables:
                        text_content += f"\n--- 第{page_num}页表格 ---\n"
                        for table_num, table in enumerate(tables, 1):
                            text_content += f"\n表格{table_num}:\n"
                            for row in table:
                                if row:
                                    # 过滤掉None值并连接单元格
                                    row_text = " | ".join([cell or "" for cell in row])
                                    text_content += f"{row_text}\n"
                        text_content += "\n"
            
            return {
                "success": True,
                "content": text_content,
                "metadata": {
                    "file_path": file_path,
                    "page_count": page_count,
                    "strategy": self.name,
                    "character_count": len(text_content)
                }
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"pdfplumber处理失败: {str(e)}",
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
        # -----------------
        
        print("--- PdfPlumberStrategy 测试 ---")
        if not os.path.exists(test_pdf_path):
            print(f"\n错误: 测试文件不存在 -> '{test_pdf_path}'")
            print("请确认文件路径是否正确。")
            return

        print(f"正在处理文件: {test_pdf_path}")

        try:
            strategy = PdfPlumberStrategy()
            result = await strategy.process(test_pdf_path)
            
            print("\n--- 处理结果 ---")
            if result["success"]:
                print("处理成功！")
                print("\n元数据:")
                pprint.pprint(result["metadata"])
                
                content = result.get('content', '')
                char_count = result.get('metadata', {}).get('character_count', 0)

                print(f"\n成功提取内容，总计 {char_count} 个字符。")
                if content:
                    print("\n提取内容（前500个字符）:")
                    print(content.strip()[:500].strip() + "...")
            else:
                print("处理失败。")
                print(f"错误信息: {result['error']}")

        except ImportError as e:
            print(f"\n依赖库导入失败: {e}")
        except Exception as e:
            print(f"测试过程中发生未知错误: {e}")
        
        print("-----------------------------")

    # 运行异步主函数
    asyncio.run(main())