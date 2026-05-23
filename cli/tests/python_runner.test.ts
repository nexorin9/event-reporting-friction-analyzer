import { spawn } from 'child_process';

const mockSpawn = jest.fn();
jest.mock('child_process', () => ({
  spawn: mockSpawn
}));

import { PythonEngineCaller, runFrictionAnalysis, runNearMissDetection } from '../src/python_runner';

describe('PythonEngineCaller', () => {
  let caller: PythonEngineCaller;

  beforeEach(() => {
    caller = new PythonEngineCaller();
    mockSpawn.mockReset();
  });

  describe('runFrictionAnalysis', () => {
    it('should call python engine with correct args', async () => {
      let capturedArgs: string[] = [];
      mockSpawn.mockImplementation((cmd: string, args: string[], options: any) => {
        capturedArgs = args;
        const mockProc = {
          pid: 1234,
          stdout: { on: (event: string, cb: (data: Buffer) => void) => {} },
          stderr: { on: (event: string, cb: (data: Buffer) => void) => {} },
          on: (event: string, cb: (code: number | null) => void) => {
            if (event === 'close') {
              setTimeout(() => cb(0), 10);
            }
          }
        } as any;
        return mockProc;
      });

      const result = await runFrictionAnalysis({});
      expect(capturedArgs).toContain('--report-type');
      expect(capturedArgs).toContain('duration');
    });

    it('should fallback to mock data when python fails', async () => {
      mockSpawn.mockImplementation((cmd: string, args: string[], options: any) => {
        const mockProc = {
          pid: null,
          stdout: { on: (event: string, cb: (data: Buffer) => void) => {} },
          stderr: { on: (event: string, cb: (data: Buffer) => void) => {} },
          on: (event: string, cb: (code: number | null) => void) => {
            if (event === 'close') {
              setTimeout(() => cb(1), 10);
            }
          }
        } as any;
        return mockProc;
      });

      const result = await runFrictionAnalysis({});
      expect(result).toBeDefined();
      expect(result.by_department).toBeDefined();
    });
  });

  describe('runNearMissDetection', () => {
    it('should call python engine with nearmiss args', async () => {
      let capturedArgs: string[] = [];
      mockSpawn.mockImplementation((cmd: string, args: string[], options: any) => {
        capturedArgs = args;
        const mockProc = {
          pid: 1234,
          stdout: { on: (event: string, cb: (data: Buffer) => void) => {} },
          stderr: { on: (event: string, cb: (data: Buffer) => void) => {} },
          on: (event: string, cb: (code: number | null) => void) => {
            if (event === 'close') {
              setTimeout(() => cb(0), 10);
            }
          }
        } as any;
        return mockProc;
      });

      const result = await runNearMissDetection({});
      expect(capturedArgs).toContain('--report-type');
      expect(capturedArgs).toContain('nearmiss');
    });

    it('should fallback to mock data when python fails', async () => {
      mockSpawn.mockImplementation((cmd: string, args: string[], options: any) => {
        const mockProc = {
          pid: null,
          stdout: { on: (event: string, cb: (data: Buffer) => void) => {} },
          stderr: { on: (event: string, cb: (data: Buffer) => void) => {} },
          on: (event: string, cb: (code: number | null) => void) => {
            if (event === 'close') {
              setTimeout(() => cb(1), 10);
            }
          }
        } as any;
        return mockProc;
      });

      const result = await runNearMissDetection({});
      expect(result).toBeDefined();
      expect(result.events).toBeDefined();
    });
  });
});