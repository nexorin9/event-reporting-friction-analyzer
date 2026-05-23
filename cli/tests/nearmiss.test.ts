import { executeNearMissCommand, NearMissCommandOptions } from '../src/commands/nearmiss';

jest.mock('../src/python_runner', () => ({
  runNearMissDetection: jest.fn().mockResolvedValue({
    total: 15,
    events: [
      { event_id: 'NM0001', department: '急诊科', signal_type: '检验危急值', anomaly_score: 0.85, risk_level: 'high' },
      { event_id: 'NM0002', department: 'ICU', signal_type: '生命体征异常', anomaly_score: 0.72, risk_level: 'medium' },
      { event_id: 'NM0003', department: '内科', signal_type: '药房退药', anomaly_score: 0.45, risk_level: 'low' },
    ],
    by_department: [
      { department: '急诊科', count: 5 },
      { department: 'ICU', count: 4 },
      { department: '内科', count: 3 },
    ]
  })
}));

describe('NearMiss Command', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('executeNearMissCommand', () => {
    it('should execute nearmiss detection with default options', async () => {
      const options: NearMissCommandOptions = {};
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();

      await executeNearMissCommand(options);

      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should handle department filter option', async () => {
      const options: NearMissCommandOptions = { dept: '急诊科' };
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();

      await executeNearMissCommand(options);

      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should handle risk level filter option', async () => {
      const options: NearMissCommandOptions = { riskLevel: 'high' };
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();

      await executeNearMissCommand(options);

      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should handle json output option', async () => {
      const options: NearMissCommandOptions = { json: true };
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();

      await executeNearMissCommand(options);

      const jsonCall = consoleSpy.mock.calls.find(call => {
        try {
          JSON.parse(call[0]);
          return true;
        } catch {
          return false;
        }
      });
      expect(jsonCall).toBeDefined();
      consoleSpy.mockRestore();
    });

    it('should handle top parameter', async () => {
      const options: NearMissCommandOptions = { top: '10' };
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();

      await executeNearMissCommand(options);

      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });
  });
});