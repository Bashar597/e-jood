
<?php
  session_start();
  //include 'login.html';
  // MySQL database credentials
  $servername = "localhost";
  $username = "root";
  $password = "your_db_password";
  $dbname = "ejood";

  // Create connection
  $conn = mysqli_connect($servername, $username, $password, $dbname);

  // Check connection
  if (!$conn) {
    die("Connection failed: " . mysqli_connect_error());}
  else{
    $signup_username = $_POST["Username"];
    $signup_password = $_POST["Password"];

    $stmt = mysqli_prepare($conn, "SELECT * FROM login WHERE Username = ?");
    mysqli_stmt_bind_param($stmt, "s", $signup_username);
    mysqli_stmt_execute($stmt);
    $result = mysqli_stmt_get_result($stmt);

    $user = null;
    while ($row = mysqli_fetch_assoc($result)) {
      $hashed = password_get_info($row['password'])['algo'] !== null;
      if ($hashed ? password_verify($signup_password, $row['password']) : hash_equals($row['password'], $signup_password)) {
        $user = $row;
        // Accounts made before passwords were hashed are converted the next time they log in
        if (!$hashed) {
          $hash = password_hash($signup_password, PASSWORD_DEFAULT);
          $stmt = mysqli_prepare($conn, "UPDATE login SET password = ? WHERE Uid = ?");
          mysqli_stmt_bind_param($stmt, "si", $hash, $row['Uid']);
          mysqli_stmt_execute($stmt);
        }
        break;
      }
    }

    if ($user) {
      session_regenerate_id(true);
      $_SESSION['user_id'] = $user['Uid'];
      $_SESSION['username'] = $user['Username'];
      $_SESSION['UserFullName'] = $user['Fname']." ".$user['Lname'];
      $_SESSION['phone'] = $user['phone'];
      $_SESSION['loggedin'] = true;

      //echo "<script>alert('".$_SESSION['username']."'); window.location.href = '/EJood';</script>";
      header('Location: index.php');
      exit;
      
    }    
      
      else{
        echo '<script>alert("Invalid Username or Password!\nPlease try again."); window.location.href = "/EJood/login.html";</script>';
    }  





    }

  // Close the database connection
  mysqli_close($conn);
          


?>


