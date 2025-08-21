"""
默认PDF处理策略
"""

from typing import Dict, Any
import PyPDF2
import os

try:
    # This works when imported as part of a package.
    from .base_strategy import ProcessingStrategy
except ImportError:
    # This works when the script is run directly.
    from base_strategy import ProcessingStrategy


class DefaultStrategy(ProcessingStrategy):
    """默认PDF处理策略 - 使用PyPDF2提取文本"""
    
    def __init__(self):
        super().__init__()
        self.name = "default"
        self.description = "默认的PDF处理策略，使用PyPDF2提取文本内容"
    
    async def process(self, file_path: str, config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        处理PDF文件
        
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
            
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                page_count = len(reader.pages)
                text_content = ""
                
                # 提取所有页面的文本
                for page_num in range(page_count):
                    page = reader.pages[page_num]
                    text_content += page.extract_text() + "\n\n"
            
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
                "error": f"PDF处理失败: {str(e)}",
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
        
        print("--- DefaultStrategy 测试 ---")
        if not os.path.exists(test_pdf_path):
            print(f"\n错误: 测试文件不存在 -> '{test_pdf_path}'")
            print("请确认文件路径是否正确。")
            return

        print(f"正在处理文件: {test_pdf_path}")

        try:
            strategy = DefaultStrategy()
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
                    print(content[:500].strip() + "...")
            else:
                print("处理失败。")
                print(f"错误信息: {result['error']}")

        except Exception as e:
            print(f"测试过程中发生未知错误: {e}")
        
        print("------------------------")

    # 运行异步主函数
    asyncio.run(main())