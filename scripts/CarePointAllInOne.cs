using System;
using System.Diagnostics;
using System.IO;
using System.Threading;

class CarePointAllInOne
{
    static void Main()
    {
        string baseDir = AppDomain.CurrentDomain.BaseDirectory;
        string frontendDir = Path.Combine(baseDir, "frontend");
        string venvPython = Path.Combine(baseDir, ".venv", "Scripts", "python.exe");
        string pythonExe = File.Exists(venvPython) ? venvPython : "python";

        Console.Title = "CarePoint HMS - Full Stack Launcher";
        Console.WriteLine("Starting CarePoint Backend & Frontend...");

        RunOnce(pythonExe, "-m flask seed-admin", baseDir);
        RunOnce(pythonExe, "-m flask seed-demo", baseDir);

        var backendPsi = new ProcessStartInfo(pythonExe, "app.py")
        {
            WorkingDirectory = baseDir,
            UseShellExecute = false
        };
        var frontendPsi = new ProcessStartInfo("cmd.exe", "/c npm.cmd run start")
        {
            WorkingDirectory = frontendDir,
            UseShellExecute = false
        };

        Process backend = Process.Start(backendPsi);
        Process frontend = Process.Start(frontendPsi);

        Thread.Sleep(3000);
        Process.Start(new ProcessStartInfo("http://localhost:3000") { UseShellExecute = true });

        Console.WriteLine();
        Console.WriteLine("CarePoint is running at http://localhost:3000");
        Console.WriteLine("Press ENTER to stop both servers and exit...");
        Console.ReadLine();

        TryKill(frontend);
        TryKill(backend);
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

    static void TryKill(Process p)
    {
        try
        {
            if (p != null && !p.HasExited) p.Kill();
        }
        catch { }
    }
}
