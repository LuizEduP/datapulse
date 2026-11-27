import { Fragment } from "react";

/** Nome sem espaços ("taxa_por_ano.csv") que, se precisar, quebra depois dos "_". */
export default function Breakable({ text }: { text: string }) {
  return (
    <>
      {text.split(/(?<=_)/).map((part, index) => (
        <Fragment key={index}>
          {index > 0 && <wbr />}
          {part}
        </Fragment>
      ))}
    </>
  );
}
