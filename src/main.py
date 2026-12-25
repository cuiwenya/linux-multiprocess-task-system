#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分布式任务模拟系统 - 主程序入口 (Python 3.9)
"""
import sys
import os
import time
import subprocess
import multiprocessing
import signal
from typing import List, Dict, Any, Optional

# 导入配置和工具
from utils import print_colored, create_banner, check_port_available, setup_logger, ProgressBar
import config

logger = setup_logger("main")

class DistributedSystem:
    """分布式系统主控制器"""
    
    def __init__(self):
        self.project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.processes = {
            "city_servers": [],
            "base_station": None,
            "travelers": []
        }
        
        self._create_directories()
        
        logger.info(f"初始化分布式系统，项目目录: {self.project_dir}")
    
    def _create_directories(self):
        """创建必要的目录"""
        directories = ["logs", "reports", "data"]
        
        for dir_name in directories:
            dir_path = os.path.join(self.project_dir, dir_name)
            os.makedirs(dir_path, exist_ok=True)
            logger.debug(f"创建目录: {dir_path}")
    
    def check_environment(self) -> bool:
        """检查运行环境"""
        print_colored("🔍 检查运行环境...", "cyan")
        
        checks = []
        
        python_version = sys.version_info
        if python_version.major == 3 and python_version.minor >= 9:
            checks.append(("✅Python版本", f"{python_version.major}.{python_version.minor}.{python_version.micro}"))
        else:
            checks.append(("❌ Python版本", f"需要3.9+，当前是{python_version.major}.{python_version.minor}"))
            return False
        
        required_modules = [
            ("socket", "网络通信"),
            ("threading", "多线程"),
            ("multiprocessing", "多进程"),
            ("json", "数据序列化"),
            ("time", "时间处理"),
            ("random", "随机数"),
            ("datetime", "日期时间")
        ]
        
        for module_name, description in required_modules:
            try:
                __import__(module_name)
                checks.append((f"✅ {description}", module_name))
            except ImportError:
                checks.append((f"❌ {description}", f"缺少模块: {module_name}"))
                return False
        
        ports_to_check = config.NETWORK_CONFIG["city_ports"] + [config.NETWORK_CONFIG["base_port"]]
        occupied_ports = []
        
        for port in ports_to_check:
            if not check_port_available(port):
                occupied_ports.append(port)
        
        if occupied_ports:
            checks.append(("⚠️  端口占用", f"被占用端口: {occupied_ports}"))
        else:
            checks.append(("✅ 端口检查", "所有端口可用"))
        
        print_colored("┌" + "─" * 50 + "┐", "white")
        for check_name, check_result in checks:
            if check_name.startswith("✅"):
                color = "green"
            elif check_name.startswith("❌"):
                color = "red"
            else:
                color = "yellow"
            print_colored(f"│ {check_name:<20} {check_result:<28} │", color)
        print_colored("└" + "─" * 50 + "┘", "white")
        
        return len([c for c in checks if c[0].startswith("❌")]) == 0
    
    def start_city_servers(self) -> List[subprocess.Popen]:
        """启动所有城市服务器"""
        print_colored(f"\n🏙️  启动城市服务器 ({len(config.CITIES)}个)...", "cyan")
        
        processes = []
        
        with ProgressBar(len(config.CITIES), prefix="启动进度:", suffix="完成") as progress:
            for i, city in enumerate(config.CITIES):
                port = config.NETWORK_CONFIG["city_ports"][i]
                
                cmd = [
                    sys.executable,
                    os.path.join(self.project_dir, "src", "city_server.py"),
                    "--city", city["name"],
                    "--port", str(port),
                    "--log", f"../logs/city_{city['name']}.log"
                ]
                
                try:
                    proc = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        bufsize=1,
                        encoding='utf-8'
                    )
                    
                    processes.append(proc)
                    
                    logger.info(f"启动城市服务器: {city['name']} (端口: {port}, PID: {proc.pid})")
                    
                    time.sleep(0.3)
                    
                except Exception as e:
                    logger.error(f"启动城市服务器 {city['name']} 失败: {e}")
                
                progress.update(1)
        
        time.sleep(2)
        
        running_servers = []
        for i, proc in enumerate(processes):
            if proc.poll() is None:
                city_name = config.CITIES[i]["name"]
                running_servers.append(city_name)
                print_colored(f"  ✅ {city_name} 启动成功", "green")
            else:
                city_name = config.CITIES[i]["name"]
                print_colored(f"  ❌ {city_name} 启动失败", "red")
        
        if running_servers:
            print_colored(f"✅ 成功启动 {len(running_servers)}/{len(config.CITIES)} 个城市服务器", "green")
            return processes
        else:
            print_colored("❌ 所有城市服务器启动失败", "red")
            return []
    
    def start_base_station(self) -> Optional[subprocess.Popen]:
        """启动基地服务器"""
        print_colored("\n🏢 启动基地服务器...", "cyan")
        
        host = config.NETWORK_CONFIG["host"]
        port = config.NETWORK_CONFIG["base_port"]
        
        cmd = [
            sys.executable,
            os.path.join(self.project_dir, "src", "base_station.py"),
            "--host", host,
            "--port", str(port),
            "--log", "../logs/base_station.log"
        ]
        
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                encoding='utf-8'
            )
            
            time.sleep(3)
            
            if proc.poll() is None:
                logger.info(f"启动基地服务器成功 (地址: {host}:{port}, PID: {proc.pid})")
                print_colored(f"✅ 基地服务器启动成功: {host}:{port}", "green")
                return proc
            else:
                logger.error("基地服务器启动失败")
                print_colored("❌ 基地服务器启动失败", "red")
                return None
                
        except Exception as e:
            logger.error(f"启动基地服务器失败: {e}")
            print_colored(f"❌ 基地服务器启动失败: {e}", "red")
            return None
    
    def assign_cities_to_travelers(self) -> Dict[str, List[tuple]]:
        """为旅行家分配城市任务"""
        print_colored("\n🧳 分配任务给旅行家...", "cyan")
        
        city_list = []
        for i, city in enumerate(config.CITIES):
            port = config.NETWORK_CONFIG["city_ports"][i]
            city_list.append((city["name"], port))
        
        assignments = {}
        num_travelers = len(config.TRAVELERS)
        
        print_colored(f"旅行家数量: {num_travelers}", "white")
        print_colored(f"城市数量: {len(city_list)}", "white")
        
        for i, traveler in enumerate(config.TRAVELERS):
            traveler_id = traveler["id"]
            assigned_cities = []
            
            for j in range(len(city_list)):
                if j % num_travelers == i:
                    assigned_cities.append(city_list[j])
            
            assignments[traveler_id] = assigned_cities
            
            print_colored(f"\n  👤 {traveler['name']} ({traveler_id}):", "yellow")
            print_colored(f"    技能: {traveler['skill']}", "white")
            print_colored(f"    分配城市: {len(assigned_cities)} 个", "green")
            
            for city_name, port in assigned_cities:
                print_colored(f"      • {city_name} (端口: {port})", "white")
        
        return assignments
    
    def start_travelers(self, assignments: Dict[str, List[tuple]]) -> List[multiprocessing.Process]:
        """启动旅行家进程"""
        print_colored(f"\n🚀 启动旅行家进程 ({len(assignments)}个)...", "cyan")
        
        processes = []
        
        with ProgressBar(len(assignments), prefix="启动进度:", suffix="完成") as progress:
            for traveler_id, city_list in assignments.items():
                traveler_info = next(
                    (t for t in config.TRAVELERS if t["id"] == traveler_id),
                    {"id": traveler_id, "name": traveler_id, "skill": ""}
                )
                
                try:
                    from traveler import run_traveler_mission
                    
                    p = multiprocessing.Process(
                        target=run_traveler_mission,
                        args=(traveler_info, city_list),
                        name=f"Traveler_{traveler_id}"
                    )
                    
                    p.start()
                    processes.append(p)
                    
                    logger.info(f"启动旅行家: {traveler_info['name']} (ID: {traveler_id}, PID: {p.pid})")
                    
                    time.sleep(0.5)
                    
                except Exception as e:
                    logger.error(f"启动旅行家 {traveler_id} 失败: {e}")
                    print_colored(f"  ❌ 旅行家 {traveler_id} 启动失败: {e}", "red")
                
                progress.update(1)
        
        print_colored(f"✅ 已启动 {len(processes)} 个旅行家进程", "green")
        return processes
    
    def monitor_system(self, traveler_processes: List[multiprocessing.Process]) -> None:
        """监控系统运行状态"""
        timeout = config.MISSION_CONFIG["mission_timeout"]
        
        print_colored(f"\n📊 监控系统运行 (超时: {timeout}秒)...", "cyan")
        
        start_time = time.time()
        last_report_time = start_time
        
        completed = 0
        total = len(traveler_processes)
        
        while completed < total and time.time() - start_time < timeout:
            # 检查完成的进程
            current_completed = sum(1 for p in traveler_processes if not p.is_alive())
            
            if current_completed > completed:
                completed = current_completed
            
            elapsed = int(time.time() - start_time)
            remaining = timeout - elapsed
            
            if time.time() - last_report_time >= 5:
                print_colored(f"  进度: {completed}/{total} 完成，剩余时间: {remaining}秒", "yellow")
                last_report_time = time.time()
            
            time.sleep(1)
        
        if completed < total:
            print_colored(f"⏰ 超时，还有 {total - completed} 个旅行家在运行", "yellow")
        
        print_colored(f"✅ 监控完成: {completed}/{total} 个旅行家完成任务", "green")
    
    def stop_system(self):
        """停止系统所有进程"""
        print_colored("\n🛑 停止系统...", "cyan")
        
        if self.processes["travelers"]:
            print_colored("停止旅行家进程...", "white")
            for p in self.processes["travelers"]:
                if p.is_alive():
                    p.terminate()
                    p.join(timeout=2)
        
        if self.processes["base_station"]:
            print_colored("停止基地服务器...", "white")
            if self.processes["base_station"].poll() is None:
                self.processes["base_station"].terminate()
                self.processes["base_station"].wait(timeout=3)
        
        if self.processes["city_servers"]:
            print_colored("停止城市服务器...", "white")
            for proc in self.processes["city_servers"]:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=2)
        
        print_colored("✅ 系统已完全停止", "green")
    
    def signal_handler(self, signum, frame):
        """信号处理函数"""
        print_colored(f"\n收到中断信号，正在停止系统...", "yellow")
        self.stop_system()
        sys.exit(0)
    
    def run(self):
        """运行分布式系统"""
        banner = create_banner(f"{config.SYSTEM_CONFIG['project_name']} v{config.SYSTEM_CONFIG['version']}")
        print_colored(banner, "cyan", "bold")
        
        print_colored(f"Python版本: {config.SYSTEM_CONFIG['python_version']}", "white")
        print_colored(f"旅行家数量: {len(config.TRAVELERS)}", "green")
        print_colored(f"城市数量: {len(config.CITIES)}", "magenta")
        print_colored(f"任务超时: {config.MISSION_CONFIG['mission_timeout']}秒", "yellow")
        
        try:
            if not self.check_environment():
                print_colored("❌ 环境检查失败，请解决问题后重试", "red")
                return
            
            city_processes = self.start_city_servers()
            if not city_processes:
                print_colored("❌ 城市服务器启动失败，系统终止", "red")
                return
            self.processes["city_servers"] = city_processes
            
            base_process = self.start_base_station()
            if not base_process:
                print_colored("❌ 基地服务器启动失败，系统终止", "red")
                self.stop_system()
                return
            self.processes["base_station"] = base_process
            
            print_colored("\n⏳ 等待系统稳定...", "cyan")
            time.sleep(3)
            
            assignments = self.assign_cities_to_travelers()
            
            traveler_processes = self.start_travelers(assignments)
            if not traveler_processes:
                print_colored("⚠️ 没有旅行家启动成功", "yellow")
            self.processes["travelers"] = traveler_processes
            
            if traveler_processes:
                self.monitor_system(traveler_processes)
            
            print_colored("\n" + "="*70, "cyan")
            print_colored("🎉 分布式任务模拟系统运行完成!", "green", "bold")
            print_colored("="*70, "cyan")
            
            reports_dir = os.path.join(self.project_dir, "reports")
            if os.path.exists(reports_dir):
                report_files = [f for f in os.listdir(reports_dir) if f.endswith('.json')]
                if report_files:
                    latest_report = max(
                        [os.path.join(reports_dir, f) for f in report_files],
                        key=os.path.getctime
                    )
                    print_colored(f"📄 查看最新报告: {latest_report}", "yellow")
                    print_colored(f"   命令: cat {latest_report} | python3 -m json.tool", "white")
            
            print_colored("\n感谢使用分布式任务模拟系统!", "cyan")
            
        except KeyboardInterrupt:
            print_colored("\n\n⚠️ 用户中断，正在停止系统...", "yellow")
        except Exception as e:
            logger.error(f"系统运行出错: {e}")
            import traceback
            traceback.print_exc()
            print_colored(f"\n❌ 系统运行出错: {e}", "red")
        finally:
            self.stop_system()

def main():
    """主函数入口"""
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    system = DistributedSystem()
    system.run()

if __name__ == "__main__":
    main()
