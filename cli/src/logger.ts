import * as fs from 'fs-extra';
import * as path from 'path';

export type LogLevel = 'debug' | 'info' | 'warn' | 'error';

export interface LogEntry {
  timestamp: string;
  level: LogLevel;
  message: string;
  data?: any;
}

export class Logger {
  private level: LogLevel;
  private logFile: string;
  private logDir: string;

  constructor(level: LogLevel = 'info', logDir: string = 'logs') {
    this.level = level;
    this.logDir = logDir;
    this.logFile = path.join(logDir, 'cli.log');
  }

  private shouldLog(level: LogLevel): boolean {
    const levels: LogLevel[] = ['debug', 'info', 'warn', 'error'];
    return levels.indexOf(level) >= levels.indexOf(this.level);
  }

  private formatEntry(entry: LogEntry): string {
    const { timestamp, level, message, data } = entry;
    let str = `[${timestamp}] [${level.toUpperCase()}] ${message}`;
    if (data) {
      str += ` ${JSON.stringify(data)}`;
    }
    return str;
  }

  private async writeLog(entry: LogEntry): Promise<void> {
    if (!this.shouldLog(entry.level)) return;

    const line = this.formatEntry(entry) + '\n';
    try {
      await fs.ensureDir(this.logDir);
      await fs.appendFile(this.logFile, line);
    } catch (e) {
      // Silently fail if logging fails
    }
  }

  public async debug(message: string, data?: any): Promise<void> {
    await this.writeLog({
      timestamp: new Date().toISOString(),
      level: 'debug',
      message,
      data
    });
  }

  public async info(message: string, data?: any): Promise<void> {
    await this.writeLog({
      timestamp: new Date().toISOString(),
      level: 'info',
      message,
      data
    });
  }

  public async warn(message: string, data?: any): Promise<void> {
    await this.writeLog({
      timestamp: new Date().toISOString(),
      level: 'warn',
      message,
      data
    });
  }

  public async error(message: string, data?: any): Promise<void> {
    await this.writeLog({
      timestamp: new Date().toISOString(),
      level: 'error',
      message,
      data
    });
  }

  public setLevel(level: LogLevel): void {
    this.level = level;
  }

  public async getLogFile(): Promise<string> {
    return this.logFile;
  }
}

// Export singleton logger
export const logger = new Logger();

export function createLogger(level: LogLevel): Logger {
  return new Logger(level);
}