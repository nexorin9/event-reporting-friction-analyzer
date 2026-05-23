import { executeFrictionCommand, FrictionCommandOptions } from '../src/commands/friction';

jest.mock('../src/python_runner', () => ({
  runFrictionAnalysis: jest.fn().mockResolvedValue({
    total_events: 210,
    overall_avg_duration: 5.2,
    by_department: [
      { department: '急诊科', avg_duration: 8.5, max_duration: 15.2, interruption_rate: 0.25, total_events: 45 },
      { department: '内科', avg_duration: 4.2, max_duration: 9.8, interruption_rate: 0.15, total_events: 30 },
      { department: '外科', avg_duration: 3.8, max_duration: 8.5, interruption_rate: 0.12, total_events: 25 },
    ]
  })
}));

describe('Friction Command', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('executeFrictionCommand', () => {
    it('should execute friction analysis with default options', async () => {
      const options: FrictionCommandOptions = {};
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();

      await executeFrictionCommand(options);

      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should handle department filter option', async () => {
      const options: FrictionCommandOptions = { dept: '急诊科' };
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();

      await executeFrictionCommand(options);

      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should handle json output option', async () => {
      const options: FrictionCommandOptions = { json: true };
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();

      await executeFrictionCommand(options);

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
      const options: FrictionCommandOptions = { top: '5' };
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();

      await executeFrictionCommand(options);

      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });
  });
});