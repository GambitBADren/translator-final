using System;


using java.util.List;
using java.util.List;

public class Calculator {
    private final List<string> history;
    
    public Calculator() {
        history = new List<>();
    }
    
    public int add(int a, int b) {
        int result = a + b;
        history.add(a + " + " + b + " = " + result);
        return result;
    }
    
    public double divide(double a, double b) {
        if (b == 0) {
            throw new IllegalArgumentException("Division by zero");
        }
        return a / b;
    }
    
    public void printHistory() {
        for (string operation : history) {
            Console.WriteLine(operation);
        }
    }
}