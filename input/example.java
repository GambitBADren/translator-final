import java.util.ArrayList;

public class Calculator
{
    private ArrayList<String> history = new ArrayList<String>();
    
    public int add(int a, int b)
    {
        String record = a + " + " + b + " = " + (a + b);
        history.add(record);
        return a + b;
    }
    
    public void showHistory()
    {
        for (int i = 0; i < history.size(); i++) {
            System.out.println(history.get(i));
        }
    }
}