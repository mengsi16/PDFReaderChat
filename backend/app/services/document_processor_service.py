"""
文档处理服务
"""

import os
import uuid
from typing import Dict, Any, Optional, List
from pathlib import Path
from fastapi import UploadFile

from app.models.database_models import ProcessedDocument, File
from app.repositories.interfaces import (
    IProcessedDocumentRepository, 
    IFileRepository
)
from tools.pdf.processor import PDFProcessor
from app.core.config import get_settings


class DocumentProcessorService:
    """文档处理服务"""
    
    def __init__(
        self,
        processed_doc_repo: IProcessedDocumentRepository,
        file_repo: IFileRepository
    ):
        self.processed_doc_repo = processed_doc_repo
        self.file_repo = file_repo
        self.pdf_processor = PDFProcessor()
        self.settings = get_settings()
        
        # 确保目录存在
        Path(self.settings.processed_documents_dir).mkdir(parents=True, exist_ok=True)
        Path(self.settings.upload_dir).mkdir(parents=True, exist_ok=True)
    
    async def process_document(
        self, 
        file: UploadFile, 
        strategy_name: str = "default",
        strategy_config: Optional[Dict[str, Any]] = None
    ) -> ProcessedDocument:
        """
        处理上传的文档
        
        Args:
            file: 上传的文件
            strategy_name: 处理策略名称
            strategy_config: 策略配置
        
        Returns:
            ProcessedDocument: 处理后的文档对象
        
        Raises:
            ValueError: 文件格式不支持或处理失败
        """
        # 验证文件类型
        if not file.filename.lower().endswith('.pdf'):
            raise ValueError("仅支持PDF文件")
        
        # 生成文件ID和保存路径
        file_id = str(uuid.uuid4())
        file_extension = os.path.splitext(file.filename)[1]
        temp_file_path = os.path.join(self.settings.upload_dir, f"{file_id}{file_extension}")
        
        try:
            # 保存临时文件
            with open(temp_file_path, "wb") as temp_file:
                content = await file.read()
                temp_file.write(content)
            
            # 创建文件记录
            file_record = File(
                id=file_id,
                filename=file.filename,
                original_title=os.path.splitext(file.filename)[0],
                file_size=len(content)
            )
            await self.file_repo.save(file_record)
            
            # 处理文档
            result = await self.process_document_by_path(
                temp_file_path, 
                strategy_name, 
                strategy_config
            )
            
            # 更新文件ID关联
            result.file_id = file_id
            result.original_filename = file.filename
            
            return await self.processed_doc_repo.save(result)
            
        finally:
            # 清理临时文件
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
    
    async def process_document_by_path(
        self,
        file_path: str,
        strategy_name: str = "default", 
        strategy_config: Optional[Dict[str, Any]] = None
    ) -> ProcessedDocument:
        """
        通过文件路径处理文档
        
        Args:
            file_path: 文件路径
            strategy_name: 处理策略名称
            strategy_config: 策略配置
        
        Returns:
            ProcessedDocument: 处理后的文档对象
        
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 处理失败
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 准备策略配置
        config = strategy_config or {}
        config["strategy_name"] = strategy_name
        
        # 处理PDF
        result = await self.pdf_processor.process_pdf(file_path, config)
        
        if not result.get("success"):
            raise ValueError(f"文档处理失败: {result.get('error', '未知错误')}")
        
        # 生成处理后文档ID
        processed_doc_id = str(uuid.uuid4())
        
        # 保存处理结果到文件
        processed_file_path = os.path.join(
            self.settings.processed_documents_dir,
            f"{processed_doc_id}.txt"
        )
        
        # 根据内容类型保存
        content = result.get("content", "")
        if isinstance(content, list):
            # 视觉策略返回的是图像列表，保存为JSON
            import json
            with open(processed_file_path, "w", encoding="utf-8") as f:
                json.dump(content, f, ensure_ascii=False, indent=2)
        else:
            # 文本内容
            with open(processed_file_path, "w", encoding="utf-8") as f:
                f.write(str(content))
        
        # 创建ProcessedDocument对象
        processed_doc = ProcessedDocument(
            id=processed_doc_id,
            file_id="",  # 将在调用方设置
            original_filename=os.path.basename(file_path),
            processed_path=processed_file_path,
            character_count=len(str(content)),
            processing_strategy=strategy_name
        )
        
        return processed_doc
    
    async def get_processed_document(self, doc_id: str) -> Optional[ProcessedDocument]:
        """
        获取处理后的文档
        
        Args:
            doc_id: 文档ID
        
        Returns:
            ProcessedDocument或None
        """
        return await self.processed_doc_repo.find_by_id(doc_id)
    
    async def get_document_payload(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """
        获取文档内容载荷
        
        Args:
            doc_id: 文档ID
        
        Returns:
            包含strategy, content, metadata的字典或None
        """
        doc = await self.get_processed_document(doc_id)
        if not doc:
            return None
        
        try:
            # 读取处理后的内容
            if os.path.exists(doc.processed_path):
                if doc.processing_strategy == "vision":
                    # 视觉策略的内容是JSON格式
                    import json
                    with open(doc.processed_path, "r", encoding="utf-8") as f:
                        content = json.load(f)
                else:
                    # 文本内容
                    with open(doc.processed_path, "r", encoding="utf-8") as f:
                        content = f.read()
                
                return {
                    "strategy": doc.processing_strategy,
                    "content": content,
                    "metadata": {
                        "doc_id": doc.id,
                        "file_id": doc.file_id,
                        "original_filename": doc.original_filename,
                        "character_count": doc.character_count,
                        "created_at": doc.created_at.isoformat()
                    }
                }
            else:
                return None
                
        except Exception:
            return None
    
    async def delete_processed_document(self, doc_id: str) -> bool:
        """
        删除处理后的文档
        
        Args:
            doc_id: 文档ID
        
        Returns:
            是否成功删除
        """
        doc = await self.get_processed_document(doc_id)
        if not doc:
            return False
        
        try:
            # 删除文件
            if os.path.exists(doc.processed_path):
                os.remove(doc.processed_path)
            
            # 删除数据库记录
            return await self.processed_doc_repo.delete(doc_id)
        except Exception:
            return False
    
    async def list_processed_documents(self) -> List[ProcessedDocument]:
        """
        列出所有处理后的文档
        
        Returns:
            ProcessedDocument列表
        """
        return await self.processed_doc_repo.find_all()
    
    def get_available_strategies(self) -> Dict[str, str]:
        """
        获取可用的处理策略
        
        Returns:
            策略名称到描述的映射
        """
        return self.pdf_processor.get_available_strategies()

if __name__ == '__main__':
    import asyncio
    import os

    # --- 模拟依赖 ---
    # 我们只需要模拟数据库仓库（Repository），因为我们要测试的是真实的文件处理。
    class MockRepository:
        """一个通用的模拟仓库，用于处理数据库操作的占位符。"""
        def __init__(self, name: str):
            self._name = name
            self._storage = {}
        
        async def save(self, item):
            print(f"[Mock {self._name}] 保存对象 (ID: {item.id})")
            self._storage[item.id] = item
            return item

        async def find_by_id(self, item_id: str):
            print(f"[Mock {self._name}] 查找对象 (ID: {item_id})")
            return self._storage.get(item_id)

    # --- 测试主函数 ---
    async def main():
        """测试DocumentProcessorService的主函数"""
        print("--- DocumentProcessorService 测试 ---")

        # 1. 初始化服务和模拟依赖
        mock_processed_doc_repo = MockRepository("ProcessedDocRepo")
        mock_file_repo = MockRepository("FileRepo")
        
        service = DocumentProcessorService(
            processed_doc_repo=mock_processed_doc_repo,
            file_repo=mock_file_repo
        )

        # 2. 准备测试文件
        # 注意：请确保此路径下的PDF文件真实存在
        PDF_PATH = r"E:\\PycharmProject\\PDFReader\\uploads\\5d8f3d0f-c6f2-4252-8cf3-aef159a14a20.pdf"
        
        if not os.path.exists(PDF_PATH):
            print(f"\n错误: 测试PDF文件不存在于路径: {PDF_PATH}")
            print("请将一个PDF文件放置在该位置，或修改脚本中的PDF_PATH变量。")
            return

        print(f"\n将使用PDF文件进行测试: {PDF_PATH}")

        # 3. 循环测试不同的处理策略
        available_strategies = service.get_available_strategies()
        strategy_list = list(available_strategies.items())

        while True:
            print("\n" + "="*50)
            print("请选择一个PDF处理策略:")
            for i, (name, desc) in enumerate(strategy_list):
                print(f"  {i+1}. {name}: {desc}")
            
            choice = input(f"请输入策略编号或名称 (输入 'q' 退出): ").strip()

            if choice.lower() == 'q':
                break

            selected_strategy_name = ""
            if choice.isdigit() and 1 <= int(choice) <= len(strategy_list):
                selected_strategy_name = strategy_list[int(choice) - 1][0]
            elif choice in available_strategies:
                selected_strategy_name = choice
            else:
                print("无效输入，请重新选择。")
                continue
            
            # 4. 执行处理并验证结果
            cleanup_path = None
            try:
                print(f"\n--- 正在使用 '{selected_strategy_name}' 策略处理PDF... ---")
                processed_doc = await service.process_document_by_path(
                    PDF_PATH, 
                    strategy_name=selected_strategy_name
                )
                cleanup_path = processed_doc.processed_path

                print(f"\n处理成功!")
                print(f"  - 处理后文档ID: {processed_doc.id}")
                print(f"  - 内容保存路径: {processed_doc.processed_path}")

                if os.path.exists(processed_doc.processed_path):
                    if selected_strategy_name == "vision":
                        # Vision策略保存的是JSON
                         print("  - 提取内容类型: JSON (图像数据)")
                    else:
                        with open(processed_doc.processed_path, 'r', encoding='utf-8') as f:
                            content_preview = f.read(300)
                        print(f"\n--- 提取内容预览 (前300字符) ---\n{content_preview}\n---------------------------------")
                else:
                    print("\n警告: 未找到处理后的内容文件！")

            except Exception as e:
                print(f"\n--- 处理失败 ---")
                print(f"错误信息: {e}")
            finally:
                # 5. 清理生成的临时文件
                if cleanup_path and os.path.exists(cleanup_path):
                    os.remove(cleanup_path)
                    print(f"\n已清理临时文件: {cleanup_path}")
        
        print("\n" + "="*50)
        print("所有测试已完成。")

    # 运行异步主函数
    asyncio.run(main())