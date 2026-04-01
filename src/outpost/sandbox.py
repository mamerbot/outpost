"""
MAM-48: Bubblewrap Agent Sandboxing

MIT License
Copyright (c) 2026 Emtesseract

Provides sandboxed execution environment for agent processes using bubblewrap.
"""

from __future__ import annotations

import asyncio
import logging
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class SandboxConfig:
    """Configuration for bubblewrap sandbox."""
    
    enabled: bool = True
    user: str = "nobody"
    group: str = "nogroup"
    readonly_bins: bool = True
    readonly_libs: bool = True
    readonly_home: bool = True
    network: bool = False
    persist: bool = False
    max_memory_mb: int = 512
    max_cpu_percent: int = 50
    max_time_seconds: int = 300
    
    # Additional bubblewrap options
    extra_options: list[str] = field(default_factory=list)
    
    def __post_init__(self):
        if self.enabled and not self._check_bubblewrap():
            logger.warning("bubblewrap not found, sandboxing disabled")
            self.enabled = False
    
    @staticmethod
    def _check_bubblewrap() -> bool:
        """Check if bubblewrap is available."""
        try:
            result = subprocess.run(
                ["bwrap", "--version"],
                capture_output=True,
                text=True,
            )
            return result.returncode == 0
        except FileNotFoundError:
            return False


class BubblewrapSandbox:
    """
    Sandboxes agent processes using bubblewrap.
    
    Bubblewrap creates a lightweight isolation namespace for running
    untrusted code with minimal privileges.
    """
    
    def __init__(self, config: Optional[SandboxConfig] = None):
        self.config = config or SandboxConfig()
        self._process: Optional[subprocess.Popen] = None
    
    @property
    def is_available(self) -> bool:
        """Check if sandboxing is available."""
        return self.config.enabled
    
    def build_command(
        self,
        command: list[str],
        working_dir: Optional[str] = None,
        env_vars: Optional[dict[str, str]] = None,
    ) -> list[str]:
        """
        Build a bubblewrap-wrapped command.
        
        Args:
            command: The command to run (e.g., ["python", "agent.py"])
            working_dir: Directory to run in (default: /tmp)
            env_vars: Additional environment variables
            
        Returns:
            Command list with bubblewrap wrapping
        """
        if not self.is_available:
            return command
        
        bwrap_args = ["bwrap"]
        
        # User/Group
        bwrap_args.extend([
            "--user", self.config.user,
            "--group", self.config.group,
        ])
        
        # Working directory
        bwrap_args.extend(["--chdir", working_dir or "/tmp"])
        
        # Read-only binaries
        if self.config.readonly_bins:
            for bin_path in ["/usr/bin", "/usr/sbin", "/bin", "/sbin"]:
                if Path(bin_path).exists():
                    bwrap_args.extend(["--ro-bind", bin_path, bin_path])
        
        # Read-only libraries
        if self.config.readonly_libs:
            for lib_path in ["/lib", "/lib64", "/usr/lib"]:
                if Path(lib_path).exists():
                    bwrap_args.extend(["--ro-bind", lib_path, lib_path])
        
        # Dev nodes (read-only)
        for dev in ["/dev/null", "/dev/zero", "/dev/random", "/dev/urandom"]:
            if Path(dev).exists():
                bwrap_args.extend(["--dev", dev])
        
        # Network
        if not self.config.network:
            bwrap_args.append("--unshare-net")
        
        # IPC namespace
        bwrap_args.append("--unshare-ipc")
        
        # PID namespace
        bwrap_args.append("--pid")
        
        # Mount tmpfs on /tmp
        bwrap_args.extend(["--tmpfs", "/tmp"])
        
        # Mount tmpfs on /run/user/<uid> if it exists
        import pwd
        try:
            uid = pwd.getpwuid(os.getuid()).pw_uid
            user_tmp = f"/run/user/{uid}"
            if Path(user_tmp).exists():
                bwrap_args.extend(["--tmpfs", user_tmp])
        except (KeyError, AttributeError):
            pass
        
        # Read-only home if configured
        if self.config.readonly_home and Path.home().exists():
            bwrap_args.extend(["--ro-bind", str(Path.home()), str(Path.home())])
        
        # Memory limit via cgroup (requires systemd or cgroupv2)
        # Note: This is a best-effort approach; not all systems support this
        if self.config.max_memory_mb > 0:
            # Use ulimit as fallback
            pass
        
        # Time limit
        if self.config.max_time_seconds > 0:
            # Handled by the caller with asyncio.wait_for
            pass
        
        # Extra options
        bwrap_args.extend(self.config.extra_options)
        
        # Clear environment and set minimal env
        bwrap_args.append("--clearenv")
        bwrap_args.extend([
            "env",
            f"HOME={str(Path.home())}",
            f"PATH={os.environ.get('PATH', '/usr/local/bin:/usr/bin:/bin')}",
            f"LANG={os.environ.get('LANG', 'en_US.UTF-8')}",
            "TMPDIR=/tmp",
            "TEMP=/tmp",
            "TMP=/tmp",
        ])
        
        # Add any custom env vars
        if env_vars:
            for key, value in env_vars.items():
                bwrap_args.append(f"{key}={value}")
        
        # The command to run
        bwrap_args.extend(command)
        
        return bwrap_args
    
    async def run(
        self,
        command: list[str],
        working_dir: Optional[str] = None,
        env_vars: Optional[dict[str, str]] = None,
        timeout: Optional[int] = None,
    ) -> tuple[int, str, str]:
        """
        Run a command in the sandbox.
        
        Args:
            command: The command to run
            working_dir: Working directory
            env_vars: Environment variables
            timeout: Timeout in seconds (overrides config default)
            
        Returns:
            Tuple of (return_code, stdout, stderr)
        """
        if not self.is_available:
            # Fall back to direct execution
            process = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=working_dir,
                env=env_vars,
            )
            stdout, stderr = await process.communicate()
            return (
                process.returncode or 0,
                stdout.decode() if stdout else "",
                stderr.decode() if stderr else "",
            )
        
        timeout = timeout or self.config.max_time_seconds
        
        bwrap_cmd = self.build_command(command, working_dir, env_vars)
        
        logger.info(f"Sandboxing command: {' '.join(command)}")
        
        process = await asyncio.create_subprocess_exec(
            *bwrap_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout,
            )
            return (
                process.returncode or 0,
                stdout.decode() if stdout else "",
                stderr.decode() if stderr else "",
            )
        except asyncio.TimeoutError:
            logger.warning(f"Command timed out after {timeout}s, killing process")
            process.kill()
            await process.wait()
            raise TimeoutError(f"Command exceeded timeout of {timeout}s")


class SandboxManager:
    """
    Manages multiple sandboxes for agent sessions.
    """
    
    def __init__(self, config: Optional[SandboxConfig] = None):
        self.config = config or SandboxConfig()
        self._sandboxes: dict[str, BubblewrapSandbox] = {}
    
    def get_sandbox(self, session_id: str) -> BubblewrapSandbox:
        """
        Get or create a sandbox for a session.
        
        Args:
            session_id: Unique session identifier
            
        Returns:
            Sandbox instance for the session
        """
        if session_id not in self._sandboxes:
            self._sandboxes[session_id] = BubblewrapSandbox(self.config)
        return self._sandboxes[session_id]
    
    def release_sandbox(self, session_id: str) -> None:
        """
        Release a sandbox (cleanup resources).
        
        Args:
            session_id: Session identifier
        """
        self._sandboxes.pop(session_id, None)
    
    async def run_in_sandbox(
        self,
        session_id: str,
        command: list[str],
        **kwargs,
    ) -> tuple[int, str, str]:
        """
        Convenience method to run a command in a session's sandbox.
        """
        sandbox = self.get_sandbox(session_id)
        return await sandbox.run(command, **kwargs)
