using System;
using java.util.List;

public class Calculator
{
    private List<string> history = new List<string>();
    
    public int add(int a, int b)
    {
        string record = a + " + " + b + " = " + (a + b);
        history.add(record);
        return a + b;
    }
    
    public void showHistory()
    {
        for (int i = 0; i < history.size(); i++) {
            Console.WriteLine(history.get(i));
        }
    }
}