<?php
session_start(); // start the session
if (!isset($_SESSION['UserFullName'])) {
  header('Location: login.html');
  exit;
}

$itemid = (int) $_GET['itemid'];


// update item status 


if ($_SERVER['REQUEST_METHOD'] == 'POST') {
  /* $itemid = $_POST['id'];
  $name = $_POST['name'];
  $email = $_POST['email']; */
  
  // Step 3: Update the record in the database
  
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
 // Invoke SMS web service to the new user's phone number
 $Assigned_Voluntteer= $_POST["volunteersddl"];
 $array = explode("#$",$Assigned_Voluntteer);

  $volunteer_id = (int) $array[0];
  $stmt = mysqli_prepare($conn, "UPDATE items SET status_id=1, volunteer_ID=? WHERE item_ID=?");
  mysqli_stmt_bind_param($stmt, "ii", $volunteer_id, $itemid);

  if (mysqli_stmt_execute($stmt)) {
    
         
      // Define the SOAP endpoint and credentials
      $endpoint = "http://api.mtcsms.com/sendsms.asmx";
      $username = "EJood";
      $password = "your_sms_password";
      $fullname = $array[2];
      $volunteer = $_SESSION['volunteer'] = $_POST['volunteer'];
      // Define the SOAP message parameters
      $sender = "EJood";
      $mobile = $array[1];
      $msg = "مرحبا ".$fullname." نرجو منك القيام باستلام التبرعات المقدمة من ".$_SESSION['donor_name']." في العنوان التالي ".$_SESSION['address']." و توصيلها الى مركزنا الرئيسي. شاكرين لك جهودك في مساعدة مجتمعك. ";
      //$msg = "مرحبا ".$array[2]." نرجو منك القيام باستلام التبرعات المقدمة على العنوان التالي و توصيلها الى مركزنا الرئيسي. شاكرين لك جهودك في مساعدة مجتمعك. ";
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
      
      
  } else {
      echo "Error updating record: " . htmlspecialchars(mysqli_stmt_error($stmt));
  }

  mysqli_close($conn);
}



// Get Item ID URL Parameter 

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


  // SQL query to insert data into users table
  $sql = "Select * from login WHERE Account_type = 'volunteers' ";


  if (mysqli_query($conn, $sql)) {
    
  } else {
    echo "Error: " . $sql . "<br>" . mysqli_error($conn);
  }
//}

$result = mysqli_query($conn, $sql);


?>









<!DOCTYPE html>
<html lang="en">

<head>
  <meta charset="utf-8">
  <meta content="width=device-width, initial-scale=1.0" name="viewport">

  <title>Assign a task</title>
  <meta content="" name="description">
  <meta content="" name="keywords">

  <!-- Favicons -->
  <link href="assets/img/gallery/e-Jood.png" rel="icon">
  <link href="assets/img/gallery/e-Jood.png" rel="apple-touch-icon">

  <!-- Google Fonts -->
  <link href="https://fonts.googleapis.com/css?family=Open+Sans:300,300i,400,400i,600,600i,700,700i|Montserrat:300,300i,400,400i,500,500i,600,600i,700,700i|Poppins:300,300i,400,400i,500,500i,600,600i,700,700i" rel="stylesheet">

  <!-- Vendor CSS Files -->
  <link href="assets/vendor/aos/aos.css" rel="stylesheet">
  <link href="assets/vendor/bootstrap/css/bootstrap.min.css" rel="stylesheet">
  <link href="assets/vendor/bootstrap-icons/bootstrap-icons.css" rel="stylesheet">
  <link href="assets/vendor/boxicons/css/boxicons.min.css" rel="stylesheet">
  <link href="assets/vendor/glightbox/css/glightbox.min.css" rel="stylesheet">
  <link href="assets/vendor/remixicon/remixicon.css" rel="stylesheet">
  <link href="assets/vendor/swiper/swiper-bundle.min.css" rel="stylesheet">

  <!-- Template Main CSS File -->
  <link href="assets/css/style.css" rel="stylesheet">

  <!-- =======================================================
  * Template Name: Bootslander - v4.10.0
  * Template URL: https://bootstrapmade.com/bootslander-free-bootstrap-landing-page-template/
  * Author: BootstrapMade.com
  * License: https://bootstrapmade.com/license/
  ======================================================== -->
</head>

<body>

  <!-- ======= Header ======= -->
  <header id="header" class="fixed-top d-flex align-items-center ">
    <div class="container d-flex align-items-center justify-content-between">

      <div class="logo">
        <h1><a href="index.html"><span>eJood</span></a></h1>
       <!-- Uncomment below if you prefer to use an image logo  -->
<!--         <a href="index.html"><img src="assets/img/gallery/e-Jood.png" alt="" class="img-fluid"></a> -->
      </div>

      <nav id="navbar" class="navbar">
      <ul>
          
          <li><a class="nav-link scrollto active" href="http://localhost/EJood/">Home</a></li>
          <li><a class="nav-link scrollto" href="#about">About</a></li>
          <li><a class="nav-link scrollto" href="itemsdashboard.php">Items</a></li>
          <li class="dropdown"><a href="#"><span>Organizations</span> <i class="bi bi-chevron-down"></i></a>
            <ul>
              <li><a href="Add_organization.php">Add Organizations</a></li>
              <li class="dropdown">
              <li><a href="display_All_Organizations.php">view organization</a></li>
            </ul>
          </li>
          <li class="dropdown"><a href="#"><span>Volunteers</span> <i class="bi bi-chevron-down"></i></a>
            <ul>
              <li><a href="Add_volunteer.php">Add Volunteers</a></li>
              <li class="dropdown">
              <li><a href="display_All_volunteers.php">view Volunteers</a></li>
            </ul>

          <li class="dropdown"><a href="#"><span>Donors</span> <i class="bi bi-chevron-down"></i></a>
            <ul>
              <li><a href="Add_donor.php">Add Donors</a></li>
              <li class="dropdown">
              <li><a href="display_all_donors.php">view Donors</a></li>
            </ul>
          </li>
          <?php
            if(isset($_SESSION['UserFullName']) && $_SESSION['UserFullName'] !== "") {
              // User is logged in, show the dropdown list
          ?>

          <li class="dropdown"><a href="#"><span><?php echo  $_SESSION['UserFullName'] ?></span> <i class="bi bi-chevron-down"></i></a>
            <ul>
              <li><a href="My_profile.php">My Profile</a></li>
              <li class="dropdown">
              <li><a href="Logout.php">Logout</a></li>
            </ul>
          </li>
            
          <?php
          } elseif(!isset($_SESSION['UserFullName'])){
          ?>
            <li><a class="nav-link scrollto" href="login.html">Login</a></li>
            <?php
          } else {
          }
          ?>

      </ul>
      </nav><!-- .navbar -->

    </div>
  </header><!-- End Header -->

  <main id="main">

    <!-- ======= Breadcrumbs Section ======= -->
    <section class="breadcrumbs">
      <div class="container">

        <div class="d-flex justify-content-between align-items-center">

            <head>Assign a Task</head>
          </ol>
        </div>

      </div>
    </section><!-- End Breadcrumbs Section -->

    <section class="inner-page">
      <div class="container">
        <div class="col-12">
            <div class="card">
                <div class="card-body">
                    <div class="card">
                        <div class="card-body">
                          <h5 class="card-title">Assign a Task</h5>
            
                          <!-- Vertical Form -->
                          <form  method="POST">
                            <div class="row mb-3">

                        
                                <label for="Volunteer" class="col-sm-2 col-form-label">Volunteer Name:</label>
                                <div class="col-sm-4">                                

                                <?php
                                
                              // Build volunteers dropdown
                              echo '<select id="volunteersddl" name="volunteersddl" class="form-select">';

                              while ($row = mysqli_fetch_assoc($result)) {
                                  echo '<option value="' . $row["Uid"] . '#$'. $row["phone"]. '#$'. $row["Fname"]. ' ' . $row["Lname"].'">' . $row["Fname"] . ' '. $row["Lname"] .'</option>';
                              }

                              echo '</select>';

                              // Close the database connection
                              mysqli_close($conn);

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


                                // SQL query to insert data into users table
                                $sql = "Select items.item_ID, items.item_name, items.time_date, items.status_id, login.adress, login.Fname, login.Lname from items INNER JOIN login ON items.donors_ID = login.Uid WHERE items.item_ID=?";
                                $stmt = mysqli_prepare($conn, $sql);
                                mysqli_stmt_bind_param($stmt, "i", $itemid);
                                mysqli_stmt_execute($stmt);
                                $result = mysqli_stmt_get_result($stmt);



                                ?>
                              </div>
</div>
                            
                              <div class="row mb-3"> 
                              <label for="Item_ID" class="col-sm-2 col-form-label">Item No.</label>
                              <div class="col-sm-10">  <?php
                              while($row = mysqli_fetch_assoc($result)) {

                                //save donor address and donor full name in variable to be sent in SMS
                                $_SESSION['donor_name'] = $row['Fname'].' '. $row['Lname'];
                                $_SESSION['address'] = $row['adress'];

                              echo "<label for='Item_ID' class='form-label' >".$row['item_ID']."</label>";
                             
                              
                              ?></div></div>
                           
                            <div class="row mb-3">
                              
                              <label for="Item_Name" class="col-sm-2 col-form-label">Item Name</label>
                              <div class="col-sm-10">
                              <?php
                             
                              echo "<label for='Item_Name' class='form-label'>".$row['item_name']."</label>";
                             
                              ?>
                              </div>
                            </div>
                        
                            <div class="row mb-3">
                              
                              <label for="Status" class="col-sm-2 col-form-label">Date of Donation</label>
                              <div class="col-sm-10">
                              
                              <?php
                             
                             echo "<label for='Item_timedate' class='form-label'>".$row['time_date']."</label>";
                             
                             
                             if ($row['status_id'] == 1 && $_SERVER['REQUEST_METHOD'] != 'POST'){
                              echo '<script>window.location.href = "/EJood/confirm_thetask.php?itemid='.$itemid.'";</script>';
                             }else{
                              if ($_SERVER['REQUEST_METHOD'] == 'POST'){
                              echo '<script>window.location.href = "/EJood/itemsdashboard.php";</script>';
                              }
                             }if ($row['status_id'] == 2 && $_SERVER['REQUEST_METHOD'] != 'POST'){
                              echo '<script>window.location.href = "/EJood/Task_cmpleted.php?itemid='.$itemid.'";</script>';
                             }

                             

                             }
                             
                             
                             ?>
                            </div></div>
                            <div class="text-center">
                              <br>
                              <br>
                              <button type="submit" class="btn btn-primary" value="Update">Assign Task</button>
                              <button type="reset" class="btn btn-secondary">Reset</button>


                            </div>
                          </form>
            <!-- Vertical Form -->
    </section>

  </main><!-- End #main -->

  <!-- ======= Footer ======= -->
  <footer id="footer">
    <div class="footer-top">
      <div class="container">
        <div class="row">

          <div class="col-lg-4 col-md-6">
            <div class="footer-info">
              <h3>eJood</h3>
              <p class="pb-3"><em>eJood is a pioneering project to transfer food, clothing and other basic things of life to the less fortunate groups in society.for more information:
              </em></p>
              <p>
                <strong>Location:</strong> Ramallah, AL-Bireh<br>
                <strong>Phone:</strong> 0569040666<br>
                <strong>Email:</strong> basharshunnar8@gmail.com<br>
              </p>
              <div class="social-links mt-3">
                <a href="#" class="twitter"><i class="bx bxl-twitter"></i></a>
                <a href="#" class="facebook"><i class="bx bxl-facebook"></i></a>
                <a href="#" class="instagram"><i class="bx bxl-instagram"></i></a>
                <a href="#" class="google-plus"><i class="bx bxl-skype"></i></a>
                <a href="#" class="linkedin"><i class="bx bxl-linkedin"></i></a>
              </div>
            </div>
          </div>

          <div class="col-lg-4 col-md-6 footer-links">
            <h4>Useful Links</h4>
            <ul>
              <li><i class="bx bx-chevron-right"></i> <a href="index.php">Home</a></li>
              <li><i class="bx bx-chevron-right"></i> <a href="index.php#about">About us</a></li>
              <li><i class="bx bx-chevron-right"></i> <a href="index.php#features">Features</a></li>
              <li><i class="bx bx-chevron-right"></i> <a href="Add_organization.php">Join us</a></li>
              <li><i class="bx bx-chevron-right"></i> <a href="Add_volunteer.php">Become a Volunteer</a></li>
            </ul>
          </div>



          <div class="col-lg-4 col-md-6 footer-newsletter">
            <h4>Our Newsletter</h4>
            <p>subscribe to our Newsletter for daily news.</p>
            <form action="" method="post">
              <input type="email" name="email"><input type="submit" value="Subscribe">
            </form>

          </div>

        </div>
      </div>
    </div>

    <div class="container">
      <div class="copyright">
        &copy; Copyright <strong><span>eJood</span></strong>. All Rights Reserved
      </div>
      <div class="credits">
        <!-- All the links in the footer should remain intact. -->
        <!-- You can delete the links only if you purchased the pro version. -->
        <!-- Licensing information: https://bootstrapmade.com/license/ -->
        <!-- Purchase the pro version with working PHP/AJAX contact form: https://bootstrapmade.com/bootslander-free-bootstrap-landing-page-template/ -->
        Designed by <a href="http://localhost/EJood/">eJood_developers</a>
      </div>
    </div>
  </footer><!-- End Footer -->

  <a href="#" class="back-to-top d-flex align-items-center justify-content-center"><i class="bi bi-arrow-up-short"></i></a>
  <div id="preloader"></div>

  <!-- Vendor JS Files -->
  <script src="assets/vendor/purecounter/purecounter_vanilla.js"></script>
  <script src="assets/vendor/aos/aos.js"></script>
  <script src="assets/vendor/bootstrap/js/bootstrap.bundle.min.js"></script>
  <script src="assets/vendor/glightbox/js/glightbox.min.js"></script>
  <script src="assets/vendor/swiper/swiper-bundle.min.js"></script>
  <script src="assets/vendor/php-email-form/validate.js"></script>

  <!-- Template Main JS File -->
  <script src="assets/js/main.js"></script>



</body>

</html>