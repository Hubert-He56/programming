import json
import datetime
import os
from typing import Dict, List, Optional, Tuple, Union


class Task:
    """任务基类，用于存储基本任务信息"""
    def __init__(self, content: str, created_at: datetime.datetime = None):
        self.content = content
        self.created_at = created_at or datetime.datetime.now()
        self.processed = False
        self.details = {}

    def to_dict(self) -> Dict:
        """将任务转换为字典格式以便存储"""
        return {
            "content": self.content,
            "created_at": self.created_at.isoformat(),
            "processed": self.processed,
            "details": self.details
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Task':
        """从字典创建任务对象"""
        task = cls(data["content"])
        task.created_at = datetime.datetime.fromisoformat(data["created_at"])
        task.processed = data["processed"]
        task.details = data["details"]
        return task


class TodoTask(Task):
    """待办任务类型"""
    def __init__(self, content: str, created_at: datetime.datetime = None, deadline: datetime.datetime = None):
        super().__init__(content, created_at)
        self.deadline = deadline
        self.completed = False
        self.priority = "medium"  # 可以是 "low", "medium", "high"

    def to_dict(self) -> Dict:
        data = super().to_dict()
        data.update({
            "type": "todo",
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "completed": self.completed,
            "priority": self.priority
        })
        return data

    @classmethod
    def from_dict(cls, data: Dict) -> 'TodoTask':
        deadline = datetime.datetime.fromisoformat(data["deadline"]) if data.get("deadline") else None
        task = cls(data["content"], deadline=deadline)
        task.created_at = datetime.datetime.fromisoformat(data["created_at"])
        task.processed = data["processed"]
        task.details = data["details"]
        task.completed = data["completed"]
        task.priority = data["priority"]
        return task


class ScheduleTask(Task):
    """日程任务类型"""
    def __init__(self, content: str, created_at: datetime.datetime = None, 
                 start_time: datetime.datetime = None, end_time: datetime.datetime = None, 
                 location: str = None):
        super().__init__(content, created_at)
        self.start_time = start_time
        self.end_time = end_time
        self.location = location

    def to_dict(self) -> Dict:
        data = super().to_dict()
        data.update({
            "type": "schedule",
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "location": self.location
        })
        return data

    @classmethod
    def from_dict(cls, data: Dict) -> 'ScheduleTask':
        start_time = datetime.datetime.fromisoformat(data["start_time"]) if data.get("start_time") else None
        end_time = datetime.datetime.fromisoformat(data["end_time"]) if data.get("end_time") else None
        task = cls(data["content"], start_time=start_time, end_time=end_time, location=data.get("location"))
        task.created_at = datetime.datetime.fromisoformat(data["created_at"])
        task.processed = data["processed"]
        task.details = data["details"]
        return task


class TaskManager:
    """任务管理器，负责任务的存储、检索和处理"""
    def __init__(self, storage_file: str = "tasks.json"):
        self.storage_file = storage_file
        self.tasks: List[Task] = []
        self.load_tasks()

    def add_task(self, content: str) -> Task:
        """添加新的未处理任务"""
        task = Task(content)
        self.tasks.append(task)
        self.save_tasks()
        return task

    def process_task(self, task_index: int, task_type: str, **kwargs) -> Union[TodoTask, ScheduleTask]:
        """处理任务，将其转换为待办或日程"""
        if task_index < 0 or task_index >= len(self.tasks):
            raise IndexError("任务索引超出范围")

        task = self.tasks[task_index]
        if task.processed:
            raise ValueError("任务已经被处理过")

        # 根据类型创建相应的任务对象
        if task_type.lower() == "todo":
            processed_task = TodoTask(task.content, task.created_at, **kwargs)
        elif task_type.lower() == "schedule":
            processed_task = ScheduleTask(task.content, task.created_at, **kwargs)
        else:
            raise ValueError(f"未知的任务类型: {task_type}")

        # 替换原任务
        self.tasks[task_index] = processed_task
        processed_task.processed = True
        self.save_tasks()
        return processed_task

    def update_task_details(self, task_index: int, details: Dict) -> Task:
        """更新任务的详细信息"""
        if task_index < 0 or task_index >= len(self.tasks):
            raise IndexError("任务索引超出范围")

        task = self.tasks[task_index]
        task.details.update(details)
        self.save_tasks()
        return task

    def get_unprocessed_tasks(self) -> List[Tuple[int, Task]]:
        """获取所有未处理的任务"""
        return [(i, task) for i, task in enumerate(self.tasks) if not task.processed]

    def get_todo_tasks(self) -> List[Tuple[int, TodoTask]]:
        """获取所有待办任务"""
        return [(i, task) for i, task in enumerate(self.tasks) 
                if task.processed and isinstance(task, TodoTask)]

    def get_schedule_tasks(self) -> List[Tuple[int, ScheduleTask]]:
        """获取所有日程任务"""
        return [(i, task) for i, task in enumerate(self.tasks) 
                if task.processed and isinstance(task, ScheduleTask)]

    def save_tasks(self):
        """保存任务到文件"""
        with open(self.storage_file, 'w', encoding='utf-8') as f:
            json.dump([task.to_dict() for task in self.tasks], f, ensure_ascii=False, indent=2)

    def load_tasks(self):
        """从文件加载任务"""
        if not os.path.exists(self.storage_file):
            self.tasks = []
            return

        with open(self.storage_file, 'r', encoding='utf-8') as f:
            try:
                tasks_data = json.load(f)
                self.tasks = []
                for task_data in tasks_data:
                    if not task_data.get("processed"):
                        self.tasks.append(Task.from_dict(task_data))
                    elif task_data.get("type") == "todo":
                        self.tasks.append(TodoTask.from_dict(task_data))
                    elif task_data.get("type") == "schedule":
                        self.tasks.append(ScheduleTask.from_dict(task_data))
            except json.JSONDecodeError:
                self.tasks = []


class AIProcessor:
    """AI处理器，负责分析用户输入并提供智能建议"""
    def __init__(self):
        # 在实际应用中，这里可能会初始化一个NLP模型或API客户端
        pass

    def analyze_text(self, text: str) -> Dict:
        """分析文本内容，确定任务类型和提取关键信息"""
        # 这里是一个简单的模拟实现，实际应用中可能会使用更复杂的NLP技术
        result = {
            "task_type": None,
            "extracted_info": {}
        }

        # 简单的关键词匹配来确定任务类型
        schedule_keywords = ["明天", "后天", "下周", "下个月", "日程", "安排", "会议", "约会", "去"]
        todo_keywords = ["待办", "记得", "提醒", "完成", "做", "任务"]

        # 检查是否包含日程关键词
        if any(keyword in text for keyword in schedule_keywords):
            result["task_type"] = "schedule"
            
            # 简单的时间提取逻辑
            if "明天" in text:
                tomorrow = datetime.datetime.now() + datetime.timedelta(days=1)
                result["extracted_info"]["start_time"] = tomorrow.replace(hour=9, minute=0, second=0, microsecond=0)
                result["extracted_info"]["end_time"] = tomorrow.replace(hour=10, minute=0, second=0, microsecond=0)
            
            # 提取可能的位置信息
            location_keywords = ["在", "到", "去"]
            for keyword in location_keywords:
                if keyword in text:
                    parts = text.split(keyword)
                    if len(parts) > 1:
                        possible_location = parts[1].split()[0] if parts[1].split() else ""
                        if possible_location:
                            result["extracted_info"]["location"] = possible_location
                            break
        
        # 检查是否包含待办关键词
        elif any(keyword in text for keyword in todo_keywords):
            result["task_type"] = "todo"
            
            # 简单的优先级判断
            priority_keywords = {"紧急": "high", "重要": "high", "高优先级": "high", "低优先级": "low"}
            for keyword, priority in priority_keywords.items():
                if keyword in text:
                    result["extracted_info"]["priority"] = priority
                    break
        
        # 如果无法确定，默认为待办
        if not result["task_type"]:
            result["task_type"] = "todo"
        
        return result

    def get_additional_info(self, task: Task) -> Dict:
        """获取任务的额外信息，如天气、交通等"""
        # 这里是一个简单的模拟实现，实际应用中可能会调用外部API
        additional_info = {}
        
        if isinstance(task, ScheduleTask) and task.location:
            # 模拟获取天气信息
            additional_info["weather"] = {
                "condition": "晴朗",
                "temperature": "25°C",
                "suggestion": "天气适宜，建议穿轻便运动装备。"
            }
            
            # 模拟获取交通信息
            additional_info["traffic"] = {
                "condition": "畅通",
                "estimated_time": "30分钟"
            }
        
        return additional_info


class UserInterface:
    """用户界面，负责处理用户输入和显示输出"""
    def __init__(self):
        self.task_manager = TaskManager()
        self.ai_processor = AIProcessor()

    def add_input(self, text: str) -> int:
        """添加用户输入到待处理区域"""
        task = self.task_manager.add_task(text)
        return self.task_manager.tasks.index(task)

    def process_input(self, task_index: int) -> Dict:
        """处理用户输入"""
        tasks = self.task_manager.get_unprocessed_tasks()
        task_indices = [i for i, _ in tasks]
        
        if task_index not in task_indices:
            return {"error": "找不到未处理的任务"}
        
        task = tasks[task_indices.index(task_index)][1]
        analysis = self.ai_processor.analyze_text(task.content)
        
        # 根据分析结果处理任务
        processed_task = self.task_manager.process_task(
            task_index, 
            analysis["task_type"], 
            **analysis["extracted_info"]
        )
        
        # 获取额外信息
        additional_info = self.ai_processor.get_additional_info(processed_task)
        if additional_info:
            self.task_manager.update_task_details(task_index, additional_info)
        
        return {
            "task": processed_task.to_dict(),
            "analysis": analysis,
            "additional_info": additional_info
        }

    def get_visualization(self) -> Dict:
        """获取可视化数据"""
        todo_tasks = self.task_manager.get_todo_tasks()
        schedule_tasks = self.task_manager.get_schedule_tasks()
        
        return {
            "todo": [task.to_dict() for _, task in todo_tasks],
            "schedule": [task.to_dict() for _, task in schedule_tasks]
        }

    def get_unprocessed_inputs(self) -> List[Dict]:
        """获取所有未处理的输入"""
        return [{
            "index": i,
            "content": task.content,
            "created_at": task.created_at.isoformat()
        } for i, task in self.task_manager.get_unprocessed_tasks()]


# 示例使用
def main():
    ui = UserInterface()
    
    # 添加一些示例输入
    task_index1 = ui.add_input("我明天去广州跑步")
    task_index2 = ui.add_input("记得完成项目报告")
    
    print("未处理的输入:")
    for task in ui.get_unprocessed_inputs():
        print(f"[{task['index']}] {task['content']} ({task['created_at']})")
    
    # 处理第一个输入
    print("\n处理第一个输入:")
    result1 = ui.process_input(task_index1)
    print(f"分析结果: {result1['analysis']}")
    print(f"任务类型: {result1['task']['type']}")
    print(f"额外信息: {result1['additional_info']}")
    
    # 处理第二个输入
    print("\n处理第二个输入:")
    result2 = ui.process_input(task_index2)
    print(f"分析结果: {result2['analysis']}")
    print(f"任务类型: {result2['task']['type']}")
    
    # 显示可视化数据
    print("\n可视化数据:")
    visualization = ui.get_visualization()
    print(f"待办任务: {len(visualization['todo'])}")
    for task in visualization['todo']:
        print(f"- {task['content']} (优先级: {task['priority']})")
    
    print(f"日程任务: {len(visualization['schedule'])}")
    for task in visualization['schedule']:
        start_time = datetime.datetime.fromisoformat(task['start_time']) if task['start_time'] else None
        location = task['location'] or "未指定地点"
        print(f"- {task['content']} (时间: {start_time.strftime('%Y-%m-%d %H:%M') if start_time else '未指定时间'}, 地点: {location})")


if __name__ == "__main__":
    main()