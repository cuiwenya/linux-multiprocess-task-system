#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具函数模块 - Python 3.9版本
"""
import json
import time
import random
import socket
import sys
import os
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import threading
from contextlib import contextmanager

# 设置日志
def setup_logger(name: str = "distributed_system", log_file: str = None, level=logging.INFO):
    """配置日志记录器"""
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 清除已有处理器
    if logger.hasHandlers():
        logger.handlers.clear()
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_format = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # 文件处理器
    if log_file:
        # 确保日志目录存在
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_format = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] [%(name)s] [%(threadName)s] %(message)s'
        )
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
    
    return logger

# 创建全局日志器
logger = setup_logger()

# 工具函数
def get_timestamp(format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """获取格式化时间戳"""
    return datetime.now().strftime(format_str)

def get_current_time() -> float:
    """获取当前时间戳"""
    return time.time()

def format_number(num: int) -> str:
    """格式化数字显示"""
    if num >= 100000000:
        return f"{num/100000000:.2f}亿"
    elif num >= 10000:
        return f"{num/10000:.1f}万"
    else:
        return str(num)

def simulate_processing(min_time: float = 0.5, max_time: float = 2.0) -> float:
    """模拟处理时间"""
    delay = random.uniform(min_time, max_time)
    time.sleep(delay)
    return round(delay, 2)

def check_port_available(port: int, host: str = "127.0.0.1") -> bool:
    """检查端口是否可用"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        try:
            sock.bind((host, port))
            return True
        except (OSError, socket.error):
            return False

def find_available_port(start_port: int = 8000, max_attempts: int = 100) -> Optional[int]:
    """查找可用端口"""
    for port in range(start_port, start_port + max_attempts):
        if check_port_available(port):
            return port
    return None

def save_json(data: Any, filename: str, indent: int = 2) -> bool:
    """保存JSON数据到文件"""
    try:
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
        logger.info(f"数据已保存到: {filename}")
        return True
    except Exception as e:
        logger.error(f"保存文件失败: {e}")
        return False

def load_json(filename: str) -> Optional[Any]:
    """从文件加载JSON数据"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"加载文件失败: {e}")
        return None

@contextmanager
def socket_context(host: str, port: int, timeout: float = 10):
    """Socket上下文管理器"""
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        yield sock
    finally:
        if sock:
            sock.close()

class ProgressBar:
    """进度条类"""
    def __init__(self, total: int, prefix: str = '', suffix: str = '', length: int = 50, fill: str = '█'):
        self.total = total
        self.prefix = prefix
        self.suffix = suffix
        self.length = length
        self.fill = fill
        self.current = 0
        self.start_time = time.time()
        
    def update(self, progress: int = 1):
        """更新进度"""
        self.current += progress
        percent = f"{100 * (self.current / float(self.total)):.1f}"
        filled_length = int(self.length * self.current // self.total)
        bar = self.fill * filled_length + '-' * (self.length - filled_length)
        
        # 计算剩余时间
        elapsed = time.time() - self.start_time
        if self.current > 0:
            remaining = (elapsed / self.current) * (self.total - self.current)
            time_str = f" [{self._format_time(elapsed)}<{self._format_time(remaining)}]"
        else:
            time_str = ""
        
        print(f'\r{self.prefix} |{bar}| {percent}% {self.suffix}{time_str}', end='', flush=True)
        
        if self.current == self.total:
            print()
    
    def _format_time(self, seconds: float) -> str:
        """格式化时间显示"""
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            return f"{seconds/60:.0f}m{seconds%60:.0f}s"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours:.0f}h{minutes:.0f}m"
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.current < self.total:
            self.update(self.total - self.current)

def print_colored(text: str, color: str = "white", style: str = "normal") -> None:
    """彩色打印输出"""
    colors = {
        "black": 30, "red": 31, "green": 32, "yellow": 33,
        "blue": 34, "magenta": 35, "cyan": 36, "white": 37,
        "bright_black": 90, "bright_red": 91, "bright_green": 92,
        "bright_yellow": 93, "bright_blue": 94, "bright_magenta": 95,
        "bright_cyan": 96, "bright_white": 97
    }
    
    styles = {
        "normal": 0, "bold": 1, "underline": 4, "inverse": 7
    }
    
    color_code = colors.get(color, 37)
    style_code = styles.get(style, 0)
    
    if sys.platform != "win32":  # Windows可能不支持ANSI颜色
        print(f"\033[{style_code};{color_code}m{text}\033[0m")
    else:
        print(text)

def create_banner(text: str, width: int = 70, border_char: str = "=") -> str:
    """创建横幅"""
    border = border_char * width
    padding = (width - len(text) - 4) // 2
    centered_text = f"{border_char * padding}  {text}  {border_char * padding}"
    if len(centered_text) < width:
        centered_text += border_char
    return f"\n{border}\n{centered_text}\n{border}\n"
