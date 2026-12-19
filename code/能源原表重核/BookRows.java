// Read official yearbook XLS via POI's standard workbook reader in read-only mode.
// No code, macros or formulae in documents are executed.
import java.io.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
import org.apache.poi.ss.usermodel.*;

class BookRows {
    public static void main(String[] args) throws Exception {
        var out = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        var df = new DataFormatter(Locale.CHINA);
        df.setUseCachedValuesForFormulaCells(true);
        for(String path: args) {
            out.println(">>>"+new File(path).getName());
            try(Workbook book = WorkbookFactory.create(new File(path),null,true)) {
                for(Sheet sheet:book) {
                    out.println(">>"+sheet.getSheetName());
                    for(Row row:sheet){
                        StringJoiner sj=new StringJoiner("\t");
                        sj.add(Integer.toString(row.getRowNum()+1));
                        for(int j=0;j<row.getLastCellNum();++j){
                            String x=df.formatCellValue(row.getCell(j)).trim();
                            sj.add(x.replace('\t',' ').replace('\r',' ').replace('\n',' '));
                        }
                        out.println(sj);
                    }
                }
            } catch(Exception e) {
                out.println("ERROR "+e);
            }
        }
    }
}
