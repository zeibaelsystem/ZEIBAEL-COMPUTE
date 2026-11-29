internal static class Program
{
    private static void Main()
    {
        int[] values = { 2, 3, 5 };
        if (values.Sum() != 10)
        {
            throw new Exception("C# smoke assertion failed");
        }
        Console.WriteLine("ZEIBAEL_DOTNET_OK");
    }
}
