SELECT E.Lname
FROM EMPLOYEE E, WORKS_ON W, PROJECT P
WHERE P.Pname=‘Aquarius’ AND
      P.Pnumber=W.Pno AND
      E.Ssn=W.Essn AND
      E.Bdate>’1957-12-31’;