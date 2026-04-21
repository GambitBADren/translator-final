using System;
using java.util.List;

public class Calculator
{
    private List<string> history = new List<>();
    
    public int add(int a, int b)
    {
        history.add(a + " + " + b + " = " + (a + b));
        return a + b;
    }
    
    public void showHistory()
    {
        Console.WriteLine(string.join("\n", history));
    }
}