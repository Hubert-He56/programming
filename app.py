from flask import Flask, render_template, request, jsonify
import json
import datetime
import os
from test import Task, TodoTask, ScheduleTask, TaskManager, AIProcessor

app = Flask(__name__)

# 初始化任务管理器和AI处理器
task_manager = TaskManager()
ai_processor = AIProcessor()

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/api/tasks/unprocessed', methods=['GET'])
def get_unprocessed_tasks():
    """获取所有未处理的任务"""
    tasks = [{
        "index": i,
        "content": task.content,
        "created_at": task.created_at.isoformat()
    } for i, task in task_manager.get_unprocessed_tasks()]
    return jsonify(tasks)

@app.route('/api/tasks/todo', methods=['GET'])
def get_todo_tasks():
    """获取所有待办任务"""
    tasks = [task.to_dict() for _, task in task_manager.get_todo_tasks()]
    return jsonify(tasks)

@app.route('/api/tasks/schedule', methods=['GET'])
def get_schedule_tasks():
    """获取所有日程任务"""
    tasks = [task.to_dict() for _, task in task_manager.get_schedule_tasks()]
    return jsonify(tasks)

@app.route('/api/tasks', methods=['POST'])
def add_task():
    """添加新任务"""
    data = request.json
    content = data.get('content')
    if not content:
        return jsonify({"error": "内容不能为空"}), 400
    
    task = task_manager.add_task(content)
    return jsonify({
        "index": task_manager.tasks.index(task),
        "content": task.content,
        "created_at": task.created_at.isoformat()
    })

@app.route('/api/tasks/<int:task_index>/process', methods=['POST'])
def process_task(task_index):
    """处理任务"""
    try:
        # 获取未处理的任务
        tasks = task_manager.get_unprocessed_tasks()
        task_indices = [i for i, _ in tasks]
        
        if task_index not in task_indices:
            return jsonify({"error": "找不到未处理的任务"}), 404
        
        task = tasks[task_indices.index(task_index)][1]
        
        # 分析文本
        analysis = ai_processor.analyze_text(task.content)
        
        # 处理任务
        processed_task = task_manager.process_task(
            task_index, 
            analysis["task_type"], 
            **analysis["extracted_info"]
        )
        
        # 获取额外信息
        additional_info = ai_processor.get_additional_info(processed_task)
        if additional_info:
            task_manager.update_task_details(task_index, additional_info)
        
        return jsonify({
            "task": processed_task.to_dict(),
            "analysis": {
                "task_type": analysis["task_type"],
                "extracted_info": {k: str(v) if isinstance(v, datetime.datetime) else v 
                                  for k, v in analysis["extracted_info"].items()}
            },
            "additional_info": additional_info
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/tasks/<int:task_index>/details', methods=['POST'])
def update_task_details(task_index):
    """更新任务详细信息"""
    try:
        data = request.json
        task = task_manager.update_task_details(task_index, data)
        return jsonify(task.to_dict())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # 确保模板目录存在
    if not os.path.exists('templates'):
        os.makedirs('templates')
    
    app.run(debug=True)