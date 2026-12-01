using System;
using System.Diagnostics;
using System.IO;
using System.Threading;

class CarePointFrontend
{
    static void Main()
    {
        string baseDir = AppDomain.CurrentDomain.BaseDirectory;
        string frontendDir = Path.Combine(baseDir, "frontend");

        Console.Title = "CarePoint Frontend (Next.js - Port 3000)";
        Console.WriteLine("==========================================");
        Console.WriteLine("  CarePoint Frontend Server (Port 3000)");
        Console.WriteLine("==========================================");

        var psi = new ProcessStartInfo("cmd.exe", "/c npm.cmd run start")
        {
            WorkingDirectory = frontendDir,
            UseShellExecute = false
        };

        using (var proc = Process.Start(psi))
        {
            Thread.Sleep(2500);
            Process.Start(new ProcessStartInfo("http://localhost:3000") { UseShellExecute = true });
            proc.WaitForExit();
        }
    }
}
