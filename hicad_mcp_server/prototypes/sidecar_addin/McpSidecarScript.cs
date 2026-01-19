// Minimal in-process sidecar script to host a named pipe inside HiCAD.
// Runs on HiCAD's STA thread to access ActiveScene reliably.
// Protocol: newline-delimited JSON messages with a "command" key.

using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Pipes;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using ISD.CAD.Contexts;
using ISD.Scripting;

namespace HiCAD.McpSidecar
{
    public class McpSidecarScript : ScriptBase
    {
        private const string PipeName = "hicad_mcp_sidecar";
        private static readonly CancellationTokenSource Cancellation = new CancellationTokenSource();
        private static readonly JavaScriptSerializer Serializer = new JavaScriptSerializer();
        private static SynchronizationContext _uiContext;

        [Context(typeof(UnconstrainedContext))]
        public static void Main()
        {
            _uiContext = SynchronizationContext.Current ?? new SynchronizationContext();
            WriteLog("Starting HiCAD MCP sidecar pipe host...");

            var context = Context;
            if (context == null)
            {
                WriteLog("No UnconstrainedContext available; cannot start pipe host.");
                return;
            }

            Task.Run(() => AcceptLoop(context));
        }

        public static UnconstrainedContext Context
        {
            get { return BaseContext as UnconstrainedContext; }
        }

        private static void AcceptLoop(UnconstrainedContext context)
        {
            while (!Cancellation.IsCancellationRequested)
            {
                try
                {
                    using (var server = new NamedPipeServerStream(
                        PipeName,
                        PipeDirection.InOut,
                        1,
                        PipeTransmissionMode.Message,
                        PipeOptions.Asynchronous,
                        4096,
                        4096))
                    {
                        server.WaitForConnection();
                        WriteLog("Client connected.");

                        using (var reader = new StreamReader(server, Encoding.UTF8))
                        using (var writer = new StreamWriter(server, Encoding.UTF8))
                        {
                            writer.AutoFlush = true;

                            while (server.IsConnected && !Cancellation.IsCancellationRequested)
                            {
                                var line = reader.ReadLine();
                                if (line == null)
                                {
                                    break;
                                }

                                var response = HandleRequest(line, context);
                                writer.WriteLine(response);
                            }
                        }
                    }
                }
                catch (OperationCanceledException)
                {
                    break;
                }
                catch (Exception ex)
                {
                    WriteLog(string.Format("Pipe host error: {0} - {1}", ex.GetType().Name, ex.Message));
                    Thread.Sleep(500);
                }
            }
        }

        private static string HandleRequest(string raw, UnconstrainedContext context)
        {
            var command = raw == null ? null : raw.Trim();
            var payload = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);

            try
            {
                var parsed = Serializer.DeserializeObject(raw) as Dictionary<string, object>;
                if (parsed != null)
                {
                    payload = parsed;
                    object cmdVal;
                    if (parsed.TryGetValue("command", out cmdVal))
                    {
                        if (cmdVal != null)
                        {
                            command = cmdVal.ToString().Trim();
                        }
                    }
                }
            }
            catch
            {
                // Fall back to raw text command.
            }

            if (command != null)
            {
                command = command.ToLowerInvariant();
            }

            if (string.IsNullOrEmpty(command))
            {
                return Serializer.Serialize(new { status = "error", message = "missing command" });
            }

            if (command == "stop")
            {
                Cancellation.Cancel();
                return Serializer.Serialize(new { status = "ok", message = "stopping" });
            }

            if (command == "ping")
            {
                return Serializer.Serialize(new { status = "ok", message = "pong" });
            }

            if (command == "active_scene_status")
            {
                return RunOnUi(context, () => CheckActiveScene(context));
            }

            return Serializer.Serialize(new { status = "error", message = string.Format("unknown command '{0}'", command) });
        }

        private static string RunOnUi(UnconstrainedContext context, Func<Dictionary<string, object>> action)
        {
            Dictionary<string, object> result = null;
            Exception error = null;
            var done = new ManualResetEvent(false);

            _uiContext.Post(
                _ =>
                {
                    try
                    {
                        result = action();
                    }
                    catch (Exception ex)
                    {
                        error = ex;
                    }
                    finally
                    {
                        done.Set();
                    }
                },
                null);

            done.WaitOne(TimeSpan.FromSeconds(5));
            done.Dispose();

            if (error != null)
            {
                return Serializer.Serialize(new { status = "error", message = error.Message, exception = error.GetType().Name });
            }

            if (result == null)
            {
                return Serializer.Serialize(new { status = "error", message = "timeout or null result" });
            }

            result["status"] = "ok";
            return Serializer.Serialize(result);
        }

        private static Dictionary<string, object> CheckActiveScene(UnconstrainedContext context)
        {
            var output = new Dictionary<string, object>(StringComparer.OrdinalIgnoreCase);
            try
            {
                var scene = context.ActiveScene;
                output["hasScene"] = scene != null;
                output["hasMainAssembly"] = (scene != null && scene.MainAssembly != null);
                output["activeViewExists"] = (scene != null && scene.ActiveView != null);
            }
            catch (Exception ex)
            {
                output["status"] = "error";
                output["message"] = ex.Message;
                output["exception"] = ex.GetType().Name;
            }
            return output;
        }

        private static void WriteLog(string message)
        {
            try
            {
                var path = Path.Combine(Path.GetTempPath(), "hicad_mcp_sidecar.log");
                File.AppendAllText(path, string.Format("{0:O} {1}{2}", DateTime.Now, message, Environment.NewLine));
            }
            catch
            {
                // Swallow logging errors.
            }
        }
    }

    // HiCAD script runners sometimes look for Program.Run() as the entry point.
    public static class Program
    {
        public static void Run()
        {
            McpSidecarScript.Main();
        }
    }
}

