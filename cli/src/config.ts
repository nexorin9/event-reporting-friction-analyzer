import * as fs from 'fs-extra';
import * as path from 'path';
import * as yaml from 'js-yaml';

export interface DepartmentMapping {
  [key: string]: string;
}

export interface ShiftDefinition {
  name: string;
  start_hour: number;
  end_hour: number;
}

export interface ThresholdConfig {
  duration_high: number;
  duration_medium: number;
  interruption_rate_high: number;
  nearmiss_high_risk_ratio: number;
}

export interface Config {
  departments: DepartmentMapping;
  shifts: ShiftDefinition[];
  thresholds: ThresholdConfig;
  output_format: string;
  cache_enabled: boolean;
  cache_size_limit_mb: number;
  log_level: string;
}

export interface ConfigOptions {
  configPath?: string;
}

const DEFAULT_CONFIG: Config = {
  departments: {
    'emergency': '急诊科',
    'internal': '内科',
    'surgery': '外科',
    'pediatric': '儿科',
    'obstetrics': '妇产科',
    'icu': 'ICU',
    'operating': '手术室',
    'outpatient': '门诊',
    'laboratory': '检验科'
  },
  shifts: [
    { name: '白班', start_hour: 8, end_hour: 18 },
    { name: '夜班', start_hour: 18, end_hour: 8 }
  ],
  thresholds: {
    duration_high: 24.0,
    duration_medium: 12.0,
    interruption_rate_high: 0.3,
    nearmiss_high_risk_ratio: 0.1
  },
  output_format: 'json',
  cache_enabled: true,
  cache_size_limit_mb: 10,
  log_level: 'info'
};

export class ConfigManager {
  private config: Config;
  private configPath: string | null = null;
  private lastModified: number = 0;

  constructor(options?: ConfigOptions) {
    this.config = { ...DEFAULT_CONFIG };
    if (options?.configPath) {
      this.configPath = options.configPath;
      this.loadConfig();
    }
  }

  public loadConfig(): boolean {
    if (!this.configPath) {
      return false;
    }

    try {
      if (!fs.existsSync(this.configPath)) {
        console.warn(`Config file not found: ${this.configPath}, using defaults`);
        return false;
      }

      const fileStats = fs.statSync(this.configPath);
      const currentModified = fileStats.mtime.getTime();

      // 如果文件没有变化,跳过重新加载
      if (currentModified === this.lastModified && this.lastModified > 0) {
        return true;
      }

      const content = fs.readFileSync(this.configPath, 'utf-8');
      const loadedConfig = yaml.load(content) as Partial<Config>;

      // 合并配置
      this.config = this.mergeConfig(DEFAULT_CONFIG, loadedConfig);
      this.lastModified = currentModified;

      console.log(`Config loaded from: ${this.configPath}`);
      return true;
    } catch (error) {
      console.warn('Failed to load config, using defaults:', error);
      return false;
    }
  }

  private mergeConfig(defaults: Config, loaded: Partial<Config>): Config {
    const result: Config = { ...defaults };

    if (loaded.departments) {
      result.departments = { ...defaults.departments, ...loaded.departments };
    }
    if (loaded.shifts && Array.isArray(loaded.shifts)) {
      result.shifts = [...defaults.shifts, ...loaded.shifts];
    }
    if (loaded.thresholds) {
      result.thresholds = { ...defaults.thresholds, ...loaded.thresholds };
    }
    if (loaded.output_format) {
      result.output_format = loaded.output_format;
    }
    if (typeof loaded.cache_enabled === 'boolean') {
      result.cache_enabled = loaded.cache_enabled;
    }
    if (typeof loaded.cache_size_limit_mb === 'number') {
      result.cache_size_limit_mb = loaded.cache_size_limit_mb;
    }
    if (loaded.log_level) {
      result.log_level = loaded.log_level;
    }

    return result;
  }

  public validateConfig(): { valid: boolean; errors: string[] } {
    const errors: string[] = [];

    // 验证科室映射
    if (!this.config.departments || Object.keys(this.config.departments).length === 0) {
      errors.push('At least one department mapping is required');
    }

    // 验证班次定义
    if (!this.config.shifts || this.config.shifts.length === 0) {
      errors.push('At least one shift definition is required');
    } else {
      for (const shift of this.config.shifts) {
        if (!shift.name) {
          errors.push('Shift name is required');
        }
        if (typeof shift.start_hour !== 'number' || shift.start_hour < 0 || shift.start_hour > 24) {
          errors.push('Shift start_hour must be between 0 and 24');
        }
        if (typeof shift.end_hour !== 'number' || shift.end_hour < 0 || shift.end_hour > 24) {
          errors.push('Shift end_hour must be between 0 and 24');
        }
      }
    }

    // 验证阈值配置
    if (this.config.thresholds) {
      if (this.config.thresholds.duration_high <= 0) {
        errors.push('duration_high threshold must be positive');
      }
      if (this.config.thresholds.duration_medium <= 0) {
        errors.push('duration_medium threshold must be positive');
      }
      if (this.config.thresholds.duration_medium >= this.config.thresholds.duration_high) {
        errors.push('duration_medium must be less than duration_high');
      }
      if (this.config.thresholds.interruption_rate_high < 0 || this.config.thresholds.interruption_rate_high > 1) {
        errors.push('interruption_rate_high must be between 0 and 1');
      }
    }

    // 验证日志级别
    const validLogLevels = ['debug', 'info', 'warn', 'error'];
    if (!validLogLevels.includes(this.config.log_level)) {
      errors.push(`log_level must be one of: ${validLogLevels.join(', ')}`);
    }

    return {
      valid: errors.length === 0,
      errors
    };
  }

  public getConfig(): Config {
    return { ...this.config };
  }

  public getDepartmentName(key: string): string {
    return this.config.departments[key] || key;
  }

  public getDepartmentKey(name: string): string {
    const entry = Object.entries(this.config.departments).find(([, value]) => value === name);
    return entry ? entry[0] : name;
  }

  public getShifts(): ShiftDefinition[] {
    return [...this.config.shifts];
  }

  public getThresholds(): ThresholdConfig {
    return { ...this.config.thresholds };
  }

  public isCacheEnabled(): boolean {
    return this.config.cache_enabled;
  }

  public getCacheSizeLimit(): number {
    return this.config.cache_size_limit_mb * 1024 * 1024; // 转换为字节
  }

  public getLogLevel(): string {
    return this.config.log_level;
  }

  public reloadConfig(): boolean {
    this.lastModified = 0;
    return this.loadConfig();
  }
}

let configManagerInstance: ConfigManager | null = null;

export function loadConfig(configPath?: string): ConfigManager {
  if (!configManagerInstance) {
    configManagerInstance = new ConfigManager({ configPath });
  } else if (configPath && configPath !== configManagerInstance['configPath']) {
    configManagerInstance = new ConfigManager({ configPath });
  }
  return configManagerInstance;
}

export function getDefaultConfig(): Config {
  return { ...DEFAULT_CONFIG };
}

export function createExampleConfigFile(outputPath: string): boolean {
  try {
    const exampleConfig: Partial<Config> = {
      departments: {
        'emergency': '急诊科',
        'internal': '内科',
        'surgery': '外科',
        'pediatric': '儿科',
        'obstetrics': '妇产科',
        'icu': 'ICU',
        'operating': '手术室',
        'outpatient': '门诊',
        'laboratory': '检验科'
      },
      shifts: [
        { name: '白班', start_hour: 8, end_hour: 18 },
        { name: '夜班', start_hour: 18, end_hour: 8 }
      ],
      thresholds: {
        duration_high: 24.0,
        duration_medium: 12.0,
        interruption_rate_high: 0.3,
        nearmiss_high_risk_ratio: 0.1
      },
      output_format: 'json',
      cache_enabled: true,
      cache_size_limit_mb: 10,
      log_level: 'info'
    };

    const yamlContent = yaml.dump(exampleConfig, { lineWidth: -1 });
    fs.writeFileSync(outputPath, yamlContent, 'utf-8');
    return true;
  } catch (error) {
    console.error('Failed to create example config file:', error);
    return false;
  }
}