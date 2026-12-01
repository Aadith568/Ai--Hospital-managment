using System;
using System.Diagnostics;
using System.IO;

class CarePointBackend
{
    static void Main()
    {
        string baseDir = AppDomain.CurrentDomain.BaseDirectory;
        string venvPython = Path.Combine(baseDir, ".venv", "Scripts", "python.exe");
        string pythonExe = File.Exists(venvPython) ? venvPython : "python";

        Console.Title = "CarePoint Backend (Flask API - Port 5000)";
        Console.WriteLine("==========================================");
        Console.WriteLine("  CarePoint Backend Server (Port 5000)");
        Console.WriteLine("==========================================");

        RunOnce(pythonExe, "-m flask seed-admin", baseDir);
        RunOnce(pythonExe, "-m flask seed-demo", baseDir);

        var psi = new ProcessStartInfo(pythonExe, "app.py")
        {
            WorkingDirectory = baseDir,
            UseShellExecute = false
        };
        using (var proc = Process.Start(psi))
        {
            proc.WaitForExit();
        }
    }

    static void RunOnce(string exe, string args, string workDir)
    {
        var psi = new ProcessStartInfo(exe, args)
        {
            WorkingDirectory = workDir,
            UseShellExecute = false
        };
        using (var proc = Process.Start(psi))
        {
            proc.WaitForExit();
        }
    }
}
