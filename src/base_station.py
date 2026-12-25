#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基地服务器模块 - Python 3.9版本
"""
import socket
import threading
import json
import time
import sys
import signal
from typing import Dict, List, Any, Optional
from datetime import datetime

# 导入配置和工具
from utils import print_colored, create_banner, format_number, setup_logger, save_json
import config

logger = setup_logger("base_station")

class BaseStation:
    """基地服务器类"""
    
    def __init__(self, host: str = "127.0.0.1", port: int = 9000):
        self.host = host
        self.port = port
        self.server_socket: Optional[socket.socket] = None
        self.running = False
        
        # 数据存储
        self.traveler_reports: Dict[str, Dict] = {}
        
        # 统计信息
        self.statistics = {
            "start_time": None,
            "end_time": None,
            "total_reports": 0,
            "total_cities_visited": 0,
            "successful_visits": 0,
            "failed_visits": 0,
            "unique_cities": set(),
            "total_population": 0,
        }
        
        # 线程锁
        self.lock = threading.Lock()
        
        logger.info(f"初始化基地服务器: {host}:{port}")
    
    def start(self) -> None:
        """启动基地服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(10)
            self.running = True
            
            self.statistics["start_time"] = time.time()
            
            # 注册信号处理
            signal.signal(signal.SIGINT, self.signal_handler)
            signal.signal(signal.SIGTERM, self.signal_handler)
            
            # 显示启动信息
            banner = create_banner("基地控制中心")
            print_colored(banner, "blue", "bold")
            
            print_colored(f"🏢 基地名称: 分布式任务控制中心", "cyan")
            print_colored(f"📡 监听地址: {self.host}:{self.port}", "blue")
            print_colored(f"👥 等待旅行家数量: {len(config.TRAVELERS)}", "yellow")
            print_colored(f"🏙️  监控城市数量: {len(config.CITIES)}", "magenta")
            print_colored(f"⏱️  任务超时: {config.MISSION_CONFIG['mission_timeout']}秒", "green")
            
            logger.info(f"基地服务器启动成功，监听 {self.host}:{self.port}")
            
            # 启动监控线程
            monitor_thread = threading.Thread(target=self.monitor_progress, name="ProgressMonitor")
            monitor_thread.daemon = True
            monitor_thread.start()
            
            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()
                    
                    thread = threading.Thread(
                        target=self.handle_report,
                        args=(client_socket, address),
                        name=f"ReportHandler_{address[1]}"
                    )
                    thread.daemon = True
                    thread.start()
                    
                    logger.debug(f"新连接来自 {address}")
                    
                except socket.timeout:
                    continue
                except OSError as e:
                    if self.running:
                        logger.error(f"接受连接时出错: {e}")
                        break
                    
        except Exception as e:
            logger.error(f"启动基地服务器失败: {e}")
            import traceback
            traceback.print_exc()
            
        finally:
            self.stop()
    
    def handle_report(self, client_socket: socket.socket, address: tuple) -> None:
        """处理旅行家报告"""
        try:
            client_socket.settimeout(config.NETWORK_CONFIG["timeout"]["base_report"])
            
            report_data = client_socket.recv(config.NETWORK_CONFIG["buffer_size"])
            
            if not report_data:
                return
            
            try:
                report = json.loads(report_data.decode('utf-8'))
                traveler_id = report.get("traveler_id", "unknown")
                traveler_name = report.get("traveler_name", traveler_id)
                
                logger.info(f"收到报告来自 {traveler_name} ({traveler_id})")
                
                with self.lock:
                    self._process_report(report)
                
                response = {
                    "status": "received",
                    "message": f"报告已接收，感谢 {traveler_name} 的辛勤工作！",
                    "timestamp": time.time(),
                    "report_count": self.statistics["total_reports"],
                    "traveler_id": traveler_id
                }
                
                client_socket.send(json.dumps(response, ensure_ascii=False).encode('utf-8'))
                
                logger.info(f"已确认接收 {traveler_name} 的报告")
                
            except json.JSONDecodeError:
                logger.error(f"无效的JSON报告来自 {address}")
                error_response = {
                    "status": "error",
                    "message": "无效的报告格式"
                }
                client_socket.send(json.dumps(error_response).encode('utf-8'))
                
        except socket.timeout:
            logger.warning(f"处理报告超时 (地址: {address})")
        except Exception as e:
            logger.error(f"处理旅行家报告时出错: {e}")
            
        finally:
            client_socket.close()
    
    def _process_report(self, report: Dict) -> None:
        """处理报告数据（内部方法，需要加锁调用）"""
        traveler_id = report.get("traveler_id")
        
        self.traveler_reports[traveler_id] = report
        self.statistics["total_reports"] += 1
        
        mission_data = report.get("mission_data", [])
        self.statistics["total_cities_visited"] += len(mission_data)
        
        for visit in mission_data:
            if visit.get("status") == "success":
                self.statistics["successful_visits"] += 1
                
                city_data = visit.get("data", {}).get("data", {})
                city_name = visit.get("data", {}).get("city", "")
                
                if city_name and city_data:
                    self.statistics["unique_cities"].add(city_name)
                    population = city_data.get("population", 0)
                    self.statistics["total_population"] += population
            else:
                self.statistics["failed_visits"] += 1
    
    def monitor_progress(self) -> None:
        """监控任务进度"""
        expected_travelers = len(config.TRAVELERS)
        
        while self.running:
            with self.lock:
                received_count = len(self.traveler_reports)
            
            if received_count > 0:
                progress = (received_count / expected_travelers) * 100
                print_colored(f"\r📊 任务进度: {received_count}/{expected_travelers} ({progress:.1f}%)", "cyan", end="")
                
                if received_count >= expected_travelers:
                    print()
                    logger.info(f"已收到所有 {expected_travelers} 个旅行家的报告")
                    time.sleep(2)
                    break
            
            time.sleep(1)
        
        if self.running:
            self.generate_final_report()
    
    def generate_final_report(self) -> None:
        """生成最终报告"""
        self.statistics["end_time"] = time.time()
        
        report_data = {
            "system_info": {
                "project": config.SYSTEM_CONFIG["project_name"],
                "version": config.SYSTEM_CONFIG["version"],
                "python_version": config.SYSTEM_CONFIG["python_version"],
                "generation_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            "mission_summary": {
                "start_time": datetime.fromtimestamp(self.statistics["start_time"]).isoformat() 
                               if self.statistics["start_time"] else None,
                "end_time": datetime.fromtimestamp(self.statistics["end_time"]).isoformat() 
                            if self.statistics["end_time"] else None,
                "duration": self.statistics["end_time"] - self.statistics["start_time"] 
                            if self.statistics["end_time"] and self.statistics["start_time"] else 0,
                "total_travelers": len(config.TRAVELERS),
                "reports_received": self.statistics["total_reports"],
                "completion_rate": (self.statistics["total_reports"] / len(config.TRAVELERS)) * 100 
                                  if len(config.TRAVELERS) > 0 else 0
            },
            "city_statistics": {
                "total_cities_visited": self.statistics["total_cities_visited"],
                "successful_visits": self.statistics["successful_visits"],
                "failed_visits": self.statistics["failed_visits"],
                "success_rate": (self.statistics["successful_visits"] / self.statistics["total_cities_visited"] * 100) 
                               if self.statistics["total_cities_visited"] > 0 else 0,
                "unique_cities_visited": list(self.statistics["unique_cities"]),
                "unique_cities_count": len(self.statistics["unique_cities"]),
                "total_population": self.statistics["total_population"],
                "formatted_population": format_number(self.statistics["total_population"])
            },
            "traveler_performance": [],
            "detailed_reports": self.traveler_reports
        }
        
        for traveler_id, report in self.traveler_reports.items():
            mission_data = report.get("mission_data", [])
            success_count = len([v for v in mission_data if v.get("status") == "success"])
            total_count = len(mission_data)
            
            traveler_perf = {
                "traveler_id": traveler_id,
                "traveler_name": report.get("traveler_name", traveler_id),
                "skill": report.get("skill", ""),
                "cities_visited": total_count,
                "successful_visits": success_count,
                "success_rate": (success_count / total_count * 100) if total_count > 0 else 0,
                "total_duration": sum(v.get("duration", 0) for v in mission_data)
            }
            
            report_data["traveler_performance"].append(traveler_perf)
        
        self.display_report(report_data)
        
        if config.SYSTEM_CONFIG.get("save_reports", True):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"../reports/final_report_{timestamp}.json"
            save_json(report_data, filename)
            
            text_report = self.generate_text_report(report_data)
            text_filename = f"../reports/final_report_{timestamp}.txt"
            with open(text_filename, 'w', encoding='utf-8') as f:
                f.write(text_report)
    
    def display_report(self, report_data: Dict) -> None:
        """显示报告"""
        banner = create_banner("任务最终报告")
        print_colored(banner, "magenta", "bold")
        
        summary = report_data["mission_summary"]
        city_stats = report_data["city_statistics"]
        
        print_colored("📊 任务概览", "cyan", "bold")
        print_colored(f"   开始时间: {summary['start_time']}", "white")
        print_colored(f"   结束时间: {summary['end_time']}", "white")
        print_colored(f"   总耗时: {summary['duration']:.2f} 秒", "yellow")
        print_colored(f"   旅行家数量: {summary['total_travelers']}", "green")
        print_colored(f"   收到报告: {summary['reports_received']}", "green")
        print_colored(f"   完成率: {summary['completion_rate']:.1f}%", 
                     "green" if summary['completion_rate'] > 90 else "yellow")
        
        print_colored("\n🌍 城市数据统计", "cyan", "bold")
        print_colored(f"   总访问次数: {city_stats['total_cities_visited']}", "white")
        print_colored(f"   成功访问: {city_stats['successful_visits']}", "green")
        print_colored(f"   失败访问: {city_stats['failed_visits']}", "red" if city_stats['failed_visits'] > 0 else "white")
        print_colored(f"   成功率: {city_stats['success_rate']:.1f}%", 
                     "green" if city_stats['success_rate'] > 90 else "yellow")
        print_colored(f"   访问城市数: {city_stats['unique_cities_count']}", "magenta")
        print_colored(f"   总人口: {city_stats['formatted_population']}", "yellow")
        
        print_colored("\n🧳 旅行家表现排名", "cyan", "bold")
        
        traveler_perf = sorted(report_data["traveler_performance"], 
                              key=lambda x: x["success_rate"], 
                              reverse=True)
        
        for i, traveler in enumerate(traveler_perf, 1):
            rank_color = "yellow" if i == 1 else "green" if i == 2 else "cyan" if i == 3 else "white"
            print_colored(f"   {i}. {traveler['traveler_name']}: "
                         f"{traveler['success_rate']:.1f}% "
                         f"({traveler['successful_visits']}/{traveler['cities_visited']}城市)", 
                         rank_color)
        
        print_colored("\n🏆 任务完成!", "green", "bold")
    
    def generate_text_report(self, report_data: Dict) -> str:
        """生成文本格式报告"""
        lines = []
        lines.append("=" * 70)
        lines.append("                   分布式任务模拟系统 - 最终报告")
        lines.append("=" * 70)
        lines.append("")
        
        lines.append("📊 任务概览")
        lines.append("-" * 40)
        summary = report_data["mission_summary"]
        lines.append(f"开始时间: {summary['start_time']}")
        lines.append(f"结束时间: {summary['end_time']}")
        lines.append(f"总耗时: {summary['duration']:.2f} 秒")
        lines.append(f"旅行家数量: {summary['total_travelers']}")
        lines.append(f"收到报告: {summary['reports_received']}")
        lines.append(f"完成率: {summary['completion_rate']:.1f}%")
        lines.append("")
        
        lines.append("🌍 城市数据统计")
        lines.append("-" * 40)
        city_stats = report_data["city_statistics"]
        lines.append(f"总访问次数: {city_stats['total_cities_visited']}")
        lines.append(f"成功访问: {city_stats['successful_visits']}")
        lines.append(f"失败访问: {city_stats['failed_visits']}")
        lines.append(f"成功率: {city_stats['success_rate']:.1f}%")
        lines.append(f"访问城市数: {city_stats['unique_cities_count']}")
        lines.append(f"访问的城市: {', '.join(city_stats['unique_cities_visited'])}")
        lines.append(f"总人口: {city_stats['formatted_population']}")
        lines.append("")
        
        lines.append("🧳 旅行家表现")
        lines.append("-" * 40)
        traveler_perf = sorted(report_data["traveler_performance"], 
                              key=lambda x: x["success_rate"], 
                              reverse=True)
        
        for i, traveler in enumerate(traveler_perf, 1):
            lines.append(f"{i}. {traveler['traveler_name']} ({traveler['skill']})")
            lines.append(f"成功率: {traveler['success_rate']:.1f}%")
            lines.append(f"访问城市: {traveler['successful_visits']}/{traveler['cities_visited']}")
            lines.append(f"总耗时: {traveler['total_duration']:.2f}秒")
            lines.append("")
        
        lines.append("=" * 70)
        lines.append("报告生成时间: " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        lines.append("=" * 70)
        
        return "\n".join(lines)
    
    def signal_handler(self, signum, frame):
        """信号处理函数"""
        logger.info(f"收到信号 {signum}，正在停止基地服务器...")
        self.stop()
    
    def stop(self) -> None:
        """停止服务器"""
        if not self.running:
            return
            
        self.running = False
        
        if self.server_socket:
            try:
                temp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                temp_socket.settimeout(1)
                temp_socket.connect((self.host, self.port))
                temp_socket.close()
            except:
                pass
            
            self.server_socket.close()
        
        if self.statistics["end_time"] is None:
            self.statistics["end_time"] = time.time()
            self.generate_final_report()
        
        logger.info("基地服务器已停止")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="基地服务器 - Python 3.9版本")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="服务器主机地址")
    parser.add_argument("--port", type=int, default=9000, help="服务器端口")
    parser.add_argument("--log", type=str, default="../logs/base_station.log", help="日志文件路径")
    
    args = parser.parse_args()
    
    logger = setup_logger("base_station", args.log)
    
    base = BaseStation(args.host, args.port)
    base.start()
