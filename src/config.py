#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置文件 - Python 3.9版本
"""

# ==================== 系统配置 ====================
SYSTEM_CONFIG = {
    "project_name": "分布式任务模拟系统",
    "version": "1.0.0",
    "python_version": "3.9+",
    "log_level": "INFO",  # DEBUG, INFO, WARNING, ERROR
    "save_logs": True,
    "save_reports": True,
    "max_workers": 10,  # 最大工作线程数
}

# ==================== 网络配置 ====================
NETWORK_CONFIG = {
    "host": "127.0.0.1",
    "base_port": 9000,
    "city_ports": [8001, 8002, 8003, 8004, 8005, 8006, 8007, 8008],
    "timeout": {
        "city_visit": 10,
        "base_report": 15,
        "socket_connect": 5,
    },
    "buffer_size": 65536,  # 64KB
}

# ==================== 城市配置 ====================
CITIES = [
    {
        "name": "北京",
        "population": 21540000,
        "area": 16410,
        "climate": "温带季风气候",
        "specialty": "烤鸭",
        "gdp": 36102,
        "description": "中国的首都，政治文化中心"
    },
    {
        "name": "上海",
        "population": 24240000,
        "area": 6340,
        "climate": "亚热带季风气候",
        "specialty": "小笼包",
        "gdp": 38701,
        "description": "中国经济中心，现代化国际大都市"
    },
    {
        "name": "广州",
        "population": 15300000,
        "area": 7434,
        "climate": "亚热带季风气候",
        "specialty": "早茶",
        "gdp": 25019,
        "description": "华南地区中心城市，历史悠久的商都"
    },
    {
        "name": "深圳",
        "population": 17560000,
        "area": 1997,
        "climate": "亚热带季风气候",
        "specialty": "科技创新",
        "gdp": 27670,
        "description": "中国硅谷，改革开放的窗口"
    },
    {
        "name": "成都",
        "population": 16580000,
        "area": 14335,
        "climate": "亚热带季风气候",
        "specialty": "火锅",
        "gdp": 17717,
        "description": "天府之国，熊猫故乡"
    },
    {
        "name": "西安",
        "population": 12950000,
        "area": 10752,
        "climate": "温带季风气候",
        "specialty": "兵马俑",
        "gdp": 10020,
        "description": "十三朝古都，历史文化名城"
    },
    {
        "name": "杭州",
        "population": 11940000,
        "area": 16853,
        "climate": "亚热带季风气候",
        "specialty": "西湖",
        "gdp": 16106,
        "description": "人间天堂，电子商务之都"
    },
    {
        "name": "南京",
        "population": 8500000,
        "area": 6587,
        "climate": "亚热带季风气候",
        "specialty": "盐水鸭",
        "gdp": 14818,
        "description": "六朝古都，江苏省会"
    }
]

# ==================== 旅行家配置 ====================
TRAVELERS = [
    {"id": "traveler_1", "name": "张明", "skill": "数据收集专家"},
    {"id": "traveler_2", "name": "李华", "skill": "网络通信高手"},
    {"id": "traveler_3", "name": "王芳", "skill": "多线程处理能手"},
    {"id": "traveler_4", "name": "刘伟", "skill": "故障恢复专家"},
]

# ==================== 任务配置 ====================
MISSION_CONFIG = {
    "mission_timeout": 45,  # 任务超时时间（秒）
    "min_processing_time": 0.5,  # 最小处理时间
    "max_processing_time": 2.0,  # 最大处理时间
    "retry_attempts": 3,  # 重试次数
    "concurrent_visits": 2,  # 并发访问城市数
}

# ==================== 显示配置 ====================
DISPLAY_CONFIG = {
    "use_colors": True,  # 是否使用彩色输出
    "show_progress_bar": True,  # 显示进度条
    "verbose_mode": True,  # 详细模式
}
