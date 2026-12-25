
<?php

  include 'sighnup.html';
  // MySQL database credentials
  $servername = "localhost";
  $username = "root";
  $password = "your_db_password";
  $dbname = "ejood";

  // Create connection
  $conn = mysqli_connect($servername, $username, $password, $dbname);

  // Check connection
  if (!$conn) {
    die("Connection failed: " . mysqli_connect_error());
  }

  // Check if the form was submitted
  //if ($_SERVER["REQUEST_METHOD"] == "POST") {
    // Retrieve form data

    $signup_firstname= $_POST["FirstName"];
    $signup_lastname = $_POST["lastName"];
    $signup_phone = $_POST["phonenumber"];
    $signup_address = $_POST["Address"];
    $signup_email = $_POST["YourEmail"];
    $signup_username = $_POST["Username"];
    $signup_password = $_POST["Password"];
    $signup_Accounttype = $_POST["Accounttype"];




    if ($signup_username === '' || $signup_password === '') {
      die('<script>alert("Please choose a username and a password."); window.location.href = "/EJood/sighnup.html";</script>');
    }

    $stmt = mysqli_prepare($conn, "SELECT Uid FROM login WHERE Username = ?");
    mysqli_stmt_bind_param($stmt, "s", $signup_username);
    mysqli_stmt_execute($stmt);
    if (mysqli_fetch_assoc(mysqli_stmt_get_result($stmt))) {
      die('<script>alert("This username is taken. Please choose another one."); window.location.href = "/EJood/sighnup.html";</script>');
    }

    // Only a hash of the password is stored
    $password_hash = password_hash($signup_password, PASSWORD_DEFAULT);
    $stmt = mysqli_prepare($conn, "INSERT INTO login (Fname,Lname,phone,adress,email,Username,password,Account_type) VALUES (?, ?, ?, ?, ?, ?, ?, ?)");
    mysqli_stmt_bind_param($stmt, "ssssssss", $signup_firstname, $signup_lastname, $signup_phone, $signup_address, $signup_email, $signup_username, $password_hash, $signup_Accounttype);

    if (mysqli_stmt_execute($stmt)) {

      // Invoke SMS web service to the new user's phone number

      // Define the SOAP endpoint and credentials
      $endpoint = "http://api.mtcsms.com/sendsms.asmx";
      $username = "EJood";
      $password = "your_sms_password";
      $fullname = $signup_firstname. " " . $signup_lastname;

      // Define the SOAP message parameters
      $sender = "EJood";
      $mobile = $signup_phone;
      $msg = "شكرا ".$fullname."لانضمامك الى بوابتنا الإلكترونية، حيث يمكنك المساهمة في خدمة مجتمعك.يمكنك الدخول الى البوابة الالكترونية من خلال العنوان التالي: https://ejood.net";
      $type = "0";
      $rule = "3";

      // Define the SOAP message XML
      $xml = '<soap12:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:soap12="http://www.w3.org/2003/05/soap-envelope">
        <soap12:Body>
          <SendMessage xmlns="http://tempuri.org/">
            <Username>' . $username . '</Username>
            <Password>' . $password . '</Password>
            <Sender>' . $sender . '</Sender>
            <Mobile>' . $mobile . '</Mobile>
            <Msg>' . $msg . '</Msg>
            <Type>' . $type . '</Type>
            <Rule>' . $rule . '</Rule>
          </SendMessage>
        </soap12:Body>
      </soap12:Envelope>';

      // Define the SOAP headers
      $headers = array(
          'Content-Type: application/soap+xml; charset=utf-8',
          'Content-Length: ' . strlen($xml),
      );

      // Send the SOAP request using cURL
      $ch = curl_init();
      curl_setopt($ch, CURLOPT_URL, $endpoint);
      curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
      curl_setopt($ch, CURLOPT_POST, true);
      curl_setopt($ch, CURLOPT_POSTFIELDS, $xml);
      curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
      $response = curl_exec($ch);
      curl_close($ch);

      // Parse the SOAP response
      $xml_response = simplexml_load_string($response);
      $ns = $xml_response->getNamespaces(true);
      $status = $xml_response->children($ns['soap12'])->Body->children()->SendMessageResponse->SendMessageResult;

      // Print the status in browser console
      echo "<script>console.log('".$status."');</script>";
      

      //Show Success Message
        echo '<script>alert("You have sugned up successfully!\nClick OK to return to the Login page..."); window.location.href = "/EJood/login.html";</script>';  }
    else {
        echo "Error: " . htmlspecialchars(mysqli_stmt_error($stmt));
      }


  //}

  // Close the database connection
  mysqli_close($conn);
?>
